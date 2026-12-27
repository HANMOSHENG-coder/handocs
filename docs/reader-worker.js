'use strict';
// Everything in this worker is local to this site. No document rendering, text
// extraction, archive writes or requests with a filename or document payload.
importScripts('./vendor/reader.min.js')
const {PDFParser, PDFPageTree, PDFPageLeaf, DecodeStream, ZipReader, BlobReader} = HanReaderLib
const MiB = 1024 * 1024
const PDF_LIMIT = 512 * MiB
const ENTRY_LIMIT = 100000
const ZIP_LIMIT = 2048 * MiB
class InputError extends Error {}

function safePath(path) {
  if (typeof path !== 'string' || path.length > 4096 ||
      /(^[a-z]:|[\\\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069\ufffd])/i.test(path) ||
      path.split('/').some(part => !part || part === '..' || part === '.')) {
    throw new InputError('发现不安全或无法识别的相对路径，请检查文件名和 ZIP 目录。')
  }
}

// Limit PDF object streams, independently of the size of the PDF or its ZIP.
const ensureBuffer = DecodeStream.prototype.ensureBuffer
DecodeStream.prototype.ensureBuffer = function (requested) {
  if (requested > 32 * MiB) throw new RangeError()
  return ensureBuffer.call(this, requested)
}

// Count actual page tree leaves, not a text pattern, OCR output, or a declared
// /Count by itself. Reject missing references and cycles rather than undercount.
function countPages(root) {
  const seen = new Set()
  function visit(node, depth) {
    if (depth > 100 || seen.has(node)) throw new Error()
    seen.add(node)
    if (node instanceof PDFPageLeaf) return 1
    if (!(node instanceof PDFPageTree)) throw new Error()
    const kids = node.Kids()
    let count = 0
    for (let i = 0; i < kids.size(); i++) count += visit(kids.lookup(i), depth + 1)
    if (count !== node.Count().asNumber()) throw new Error()
    return count
  }
  return visit(root, 0)
}

async function inspect({path, file, member}) {
  const bytes = member ? member.uncompressedSize : file.size
  const row = (status, pages = null) => ({path, pages, bytes, status})
  if (member?.encrypted) return row('encrypted')
  if (bytes > PDF_LIMIT) return row('too_large')
  if (!bytes) return row('empty', 0)
  try {
    const data = member ? await unpack(member) : new Uint8Array(await file.arrayBuffer())
    const tail = new TextDecoder('latin1').decode(data.subarray(-2048))
    if (data.length !== bytes || !/startxref\s+\d+\s+%%EOF/.test(tail)) return row('unreadable')
    const context = await PDFParser.forBytesWithOptions(data, Infinity, true).parseDocument()
    if (context.trailerInfo.Encrypt) return row('encrypted')
    const catalog = context.lookup(context.trailerInfo.Root)
    const pages = countPages(catalog.Pages())
    return row(pages > 1000 ? 'too_many_pages' : pages ? 'ready' : 'empty', pages)
  } catch (err) {
    if (err instanceof InputError) throw err
    return row('unreadable')
  }
}

// Content is streamed separately from metadata. Reject excessive central
// directory / header reads before allocating them.
class ArchiveSource extends BlobReader {
  async readUint8Array(offset, length) {
    if (length > 16 * MiB) throw new InputError('ZIP 目录超过 16 MiB，请分成几个压缩包再清点。')
    return super.readUint8Array(offset, length)
  }
}

async function unpack(entry) {
  if (entry.compressionMethod === 8) {
    try { new DecompressionStream('deflate-raw') }
    catch { throw new InputError('此浏览器无法解压 ZIP，请先在本机解压，再选择文件夹。') }
  }
  if (![0, 8].includes(entry.compressionMethod)) throw new Error()
  const data = new Uint8Array(entry.uncompressedSize)
  let current = 0
  await entry.getData(new WritableStream({
    write(chunk) {
      if (current + chunk.length > data.length) throw new Error()
      data.set(chunk, current)
      current += chunk.length
    }
  }))
  if (current !== data.length) throw new Error()
  return data
}

// zip.js honors Unicode extra fields and UTF-8. Try GB18030 for older Windows
// archives without a UTF-8 flag, then let the library fall back to CP437.
function decodeText(bytes, encoding, type) {
  if (type === 'filename' && encoding.toLowerCase() === 'cp437') {
    try { return new TextDecoder('gb18030', {fatal: true}).decode(bytes) }
    catch { return undefined }
  }
}

async function inventory(entries) {
  const queue = []
  const paths = new Set()
  let skipped = 0, expanded = 0, members = 0, lastReport = -Infinity
  function report(done, total, path) {
    const now = performance.now()
    if (now - lastReport < 45 && done !== total) return
    lastReport = now
    postMessage({progress: {done, total, path}})
  }
  function add(task) {
    safePath(task.path)
    const key = task.path.normalize('NFC')
    if (paths.has(key)) throw new InputError('发现同名文件，请保留不同的上级目录，或分开清点。')
    if (queue.length >= ENTRY_LIMIT) throw new InputError('单次最多清点 10 万份 PDF，请分批选择。')
    paths.add(key)
    queue.push(task)
  }
  for (const {file, path} of entries) {
    if (!(file instanceof Blob)) throw new InputError('无法访问本机文件，请重新选择。')
    if (/\.pdf$/i.test(path)) {
      add({path, file})
      continue
    }
    if (!/\.zip$/i.test(path)) continue
    safePath(path)
    if (file.size > ZIP_LIMIT) throw new InputError('单个 ZIP 请控制在 2 GiB 以内。也可以解压后选择文件夹。')
    report(0, 0, path)
    const zip = new ZipReader(new ArchiveSource(file), {
      useWebWorkers: false, strictness: 'strict', checkCrc32: true,
      checkOverlappingEntry: true, decodeText
    })
    try {
      for await (const member of zip.getEntriesGenerator()) {
        if (++members > ENTRY_LIMIT) throw new InputError('ZIP 内条目总数超过 10 万，请分批清点。')
        if (!Number.isSafeInteger(member.uncompressedSize) || member.uncompressedSize < 0) throw new Error()
        expanded += member.uncompressedSize
        if (expanded > ZIP_LIMIT) throw new InputError('ZIP 展开后合计超过 2 GiB，请分批清点。')
        if (member.directory) continue
        const name = member.filename
        safePath(name)
        const unixType = member.unixMode & 0xf000
        if (member.symlink || (unixType && unixType !== 0x8000) || /\.zip$/i.test(name)) {
          skipped++
          continue
        }
        if (!/\.pdf$/i.test(name) || name.startsWith('__MACOSX/') || /(^|\/)\._/.test(name)) continue
        add({path: path + '/' + name, member})
      }
    } catch (err) {
      if (err instanceof InputError) throw err
      throw new InputError('ZIP 无法读取，请检查压缩包是否完整、加密、含重名或异常路径。也可以先在本机解压。')
    }
  }
  queue.sort((a, b) => a.path < b.path ? -1 : a.path > b.path ? 1 : 0)
  const files = []
  for (const item of queue) {
    report(files.length, queue.length, item.path)
    files.push(await inspect(item))
  }
  report(files.length, files.length, '')
  return {schema: 'handocs.inventory.v1', files, skipped}
}

self.onmessage = async ({data}) => {
  try { postMessage({result: await inventory(data)}) }
  catch (err) {
    postMessage({error: err instanceof InputError ? err.message : '无法完成清点，请检查文件或分批重试。'})
  }
}
