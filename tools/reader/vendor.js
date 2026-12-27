// To rebuild docs/vendor/reader.min.js, run in tools/reader:
// npm ci --ignore-scripts --no-audit --no-fund && npm run build
// Redistribute reader-LICENSE.txt + Apache-2.0.txt alongside the output.
// Audit bundled notices again whenever updating the pinned dependencies.
// Use just the object and page tree parser. No rendering, text or annotation APIs.
export {default as PDFParser} from 'pdf-lib/es/core/parser/PDFParser'
export {default as PDFPageTree} from 'pdf-lib/es/core/structures/PDFPageTree'
export {default as PDFPageLeaf} from 'pdf-lib/es/core/structures/PDFPageLeaf'
export {default as DecodeStream} from 'pdf-lib/es/core/streams/DecodeStream'
// Use native DecompressionStream inside our worker, without wasm or nested workers.
export {ZipReader} from './node_modules/@zip.js/zip.js/lib/core/zip-reader.js'
export {BlobReader} from './node_modules/@zip.js/zip.js/lib/core/io.js'
