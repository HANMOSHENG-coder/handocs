'use strict';
(() => {
 document.documentElement.classList.add('interactive')
 const id = name => document.getElementById(name)
 const screens = document.querySelectorAll('#preview button[data-screen]')
 function showScreen(button) {
  for (const item of screens) {
   item.setAttribute('aria-pressed', String(item === button))
   id(item.dataset.screen).hidden = item !== button
  }
 }
 for (const button of screens) button.onclick = () => showScreen(button)
 showScreen(screens[0])
 document.querySelector('#preview .choice-bar').hidden = false
 const nightNote = id('shift-note').textContent
 const shifts = document.querySelectorAll('button[data-shift]')
 for (const button of shifts) button.onclick = () => {
  for (const option of shifts) option.setAttribute('aria-pressed', String(option === button))
  const shift = button.dataset.shift
  id('office').dataset.shift = shift
  id('shift-note').textContent = shift === 'day'
   ? '超过派发时段，或员工回到电脑前，办公电脑完成当前页后暂停领取新页。'
   : nightNote
 }

 const fields = [...document.querySelectorAll('#settings input')]
 const presets = document.querySelectorAll('button[data-preset]')
 const format = number => number.toLocaleString('zh-CN', {maximumFractionDigits: 2})
 const defaults = fields.map(field => field.value)
 const examples = {archive: defaults, small: [100, 10, 4, 2, 8, 60, 60, 20, 448]}
 function calculate(preset) {
  for (const button of presets) button.setAttribute('aria-pressed', String(button === preset))
  const invalid = fields.find(field => !field.validity.valid)
  id('invalid').hidden = !invalid
  id('totals').hidden = id('batches').hidden = !!invalid
  if (invalid) {
   const label = invalid.closest('label').firstChild.textContent
   const step = invalid.step ? '，以 ' + invalid.step + ' 为步长' : '，请填整数'
   id('invalid').textContent = label + '应为 ' + Number(invalid.min) + ' 至 ' + format(Number(invalid.max)) + step + '。'
   return
  }
  const [count, length, nodes, rate, hours, usage, hostRate, bandwidth, pageSize] = fields.map(field => field.valueAsNumber)
  // Use integer tenths and half-hours so exact multiples don't add a phantom night.
  const pages = Math.ceil(count * Math.round(length * 10) / 10)
  const units = nodes * Math.round(rate * 10) * Math.round(hours * 2) * 30 * usage
  const minutes = hours * 60
  const wire = bandwidth * 1e6 * 60 / (pageSize * 1024 * 8)
  const capacity = Math.floor(Math.min(units / 1000, hostRate * minutes, wire * minutes))
  const nights = capacity ? Math.ceil(pages / capacity) : null
  const batches = Math.max(Math.ceil(count / 100), Math.ceil(pages / 1000))
  id('pages').textContent = format(pages)
  id('throughput').textContent = format(capacity)
  id('nights').textContent = nights === null ? "不足 1 页" : format(nights)
  id('batches').textContent = batches > 1
   ? '按份数和页数估算，至少分 ' + format(batches) + ' 批。大文件可能需要更多批次。'
   : '份数和页数在单批范围内，提交前还需核对文件大小。'
 }
 for (const button of presets) button.onclick = () => {
  const values = examples[button.dataset.preset]
  fields.forEach((field, i) => { field.value = values[i] })
  calculate(button)
 }
 id('settings').oninput = () => calculate(null)
 calculate(document.querySelector('button[data-preset="archive"]'))

 id('copy').onclick = async () => {
  const installs = [...document.querySelectorAll('.platforms article')].map(item =>
   '  - ' + item.querySelector('h3').textContent + ' · ' + item.querySelector('.requirements').textContent + '。' +
   item.querySelector('.instruction').textContent)
  const steps = [...document.querySelectorAll('.steps li')].map(item =>
   '- [ ] ' + item.querySelector('h3').textContent + '。' + item.querySelector('p').textContent)
  const text = ['HanDocs 2.2 联网测试版 · 第 2 版 · 企业内网试点清单', '',
   '- [ ] 只在可信内网试跑。核对授权范围、设备名单和资料留存要求，同组设备可见完整页图。',
   '- [ ] 按设备选择安装包，核对下载来源和 SHA-256 校验值。首次需联网准备运行组件。Mac 和 Windows 可从应用内下载、离线导入或从获批内网主机获取模型。',
   ...installs,
   ...steps,
   '- [ ] 请核对组员访问主机内网 TCP 18872 的权限。先试跑内置样例，再处理已获授权的文件。',
   '- [ ] 打开交付复核，检查缺页、表格和图片，导出记录。记录每台电脑实际速度，试点结束撤销临时设备权限。'
  ].join('\n')
  const fallback = id('fallback')
  try {
   await navigator.clipboard.writeText(text)
   id('copy-note').textContent = '已复制，可发给负责内网试点的同事。'
   fallback.hidden = true
  } catch {
   id('copy-note').textContent = '浏览器未授权复制，请复制下方清单。'
   fallback.value = text
   fallback.hidden = false
   fallback.focus()
   fallback.select()
  }
 }
})()
