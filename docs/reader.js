'use strict';
// The UI retains no worker or raw buffers once a scan finishes or is cancelled.
(() => {
  const workerUrl = new URL('./reader-worker.js', document.currentScript.src)
  function read(entries, {onProgress, signal} = {}) {
    return new Promise((resolve, reject) => {
      let worker, deadline
      function finish(error, result) {
        clearTimeout(deadline)
        signal?.removeEventListener('abort', abort)
        worker?.terminate()
        if (error) reject(error)
        else resolve(result)
      }
      function abort() {
        finish(new DOMException('已取消清点。', 'AbortError'))
      }
      function watch() {
        clearTimeout(deadline)
        deadline = setTimeout(() => finish(new Error(
          '单项读取时间过长，已停止清点。请分批选择，或改用本机工具。'
        )), 60000)
      }
      function unavailable() {
        finish(new Error('浏览器无法启动本地清点。请通过本机预览网址打开，或用本机工具生成 JSON 清单。'))
      }

      if (signal?.aborted) return abort()
      if (!Array.isArray(entries)) return finish(new Error('请选择本机文件。'))
      try {
        worker = new Worker(workerUrl)
        worker.onerror = worker.onmessageerror = unavailable
        signal?.addEventListener('abort', abort, {once: true})
        worker.onmessage = ({data}) => {
          if (data.progress) {
            watch()
            try { onProgress?.(data.progress) }
            catch (err) { finish(err) }
          } else if (data.error) {
            finish(new Error(data.error))
          } else {
            finish(null, data.result)
          }
        }
        watch()
        worker.postMessage(entries.map(({file, path}) => ({file, path})))
      } catch {
        unavailable()
      }
    })
  }
  window.HanReader = Object.freeze({read})
})()
