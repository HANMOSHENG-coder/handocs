'use strict';
(() => {
 const instructions = {
  inventory: '请用 $handocs 在本机清点 PDF、估算费用并推荐解析方式，缺少资料路径时先问我。若我明确选择受邀解析并提供客户邀请文件路径，请核对设备、费用及资料范围，等我确认再上传可公开的测试 PDF、自动验收并下载 ZIP 和 Obsidian 笔记。',
  organize: '请用 $handocs 先问我交付目录的路径，再核对已下载的文稿包、知识库包和清单。保留原文件，在新目录生成可浏览的交付索引。',
  remote: '请用 $handocs 帮我做受邀解析，缺少资料或客户邀请文件的路径时先问我。列出页数、模拟费用和接收设备，说明谁能看到文件。等我确认再上传可公开的测试 PDF、自动验收并下载 ZIP 和 Obsidian 笔记。'
 }
 for (const button of document.querySelectorAll('[data-skill-copy]')) {
  const text = instructions[button.dataset.skillCopy]
  const label = button.querySelector('span') || button
  const original = label.textContent
  const status = button.closest('#prepare')?.querySelector('[role="status"]')
  if (!status) button.setAttribute('aria-live', 'polite')
  let timer
  button.addEventListener('click', async () => {
   clearTimeout(timer)
   let copied = false
   try {
    await navigator.clipboard.writeText(text)
    copied = true
   } catch {
    // Keep instructions off the page even if the browser denies clipboard access.
   }
   label.textContent = copied ? '已复制' : (status ? original : '请允许复制')
   if (status) {
    status.classList.toggle('error', !copied)
    status.textContent = copied ? '已复制，粘贴到 AI 助手即可。' : '请允许浏览器访问剪贴板后重试。'
   }
   timer = setTimeout(() => {
    label.textContent = original
    if (status) status.textContent = ''
   }, 3500)
  })
 }
})()
