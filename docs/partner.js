'use strict';
(() => {
 const el = id => document.getElementById(id)
 const devices = document.querySelectorAll('[data-os]')
 const panels = document.querySelectorAll('[data-panel], [data-steps]')
 function selectDevice(os) {
  el('requestText').hidden = el('copyStatus').hidden = true
  for (const button of devices) {
   button.setAttribute('aria-pressed', String(button.dataset.os === os))
  }
  for (const panel of panels) {
   panel.hidden = (panel.dataset.panel || panel.dataset.steps) !== os
  }
 }
 for (const button of devices) {
  button.addEventListener('click', () => selectDevice(button.dataset.os))
 }

 el('copyRequest').onclick = async () => {
  const current = document.querySelector('[data-os][aria-pressed=true]')
  const system = current.textContent.trim()
  const request = '你好，我想预约 HanDocs ' + system + ' 算力联测。系统版本【填写】，处理器型号与架构【填写】，内存【填写】，可用磁盘空间【填写】，联测时段【填写】。请确认接入条件并提供对应的测试说明。'
  const notice = el('copyStatus'), text = el('requestText')
  text.textContent = request
  text.hidden = false
  try {
   await navigator.clipboard.writeText(request)
   notice.textContent = '模板已复制，请补全后私发给邀请人。'
  } catch {
   notice.textContent = '请手动复制下方模板。'
  }
  notice.hidden = current.getAttribute('aria-pressed') !== 'true'
 }

 const form = el('workload')
 const inputs = [...form.querySelectorAll('input')]
 const number = n => n.toLocaleString('zh-CN', {maximumFractionDigits: 3})
 const money = mills => (mills < 0 ? '−' : '') + '¥' + (Math.abs(mills)/1000).toLocaleString('zh-CN', {minimumFractionDigits: 3, maximumFractionDigits: 3})
 const duration = h => h === 0 || h >= 1 ? number(h) + ' 小时' : number(h*60) + ' 分钟'

 function forecast() {
  const error = el('badInput')
  const invalid = inputs.find(input => !input.validity.valid)
  for (const field of inputs) field.setAttribute('aria-invalid', String(!field.validity.valid))
  error.hidden = !invalid
  if (invalid) {
   const label = invalid.labels[0].firstChild.textContent
   const unit = invalid.step ? '，最多 ' + invalid.step.split('.')[1].length + ' 位小数' : '，请填整数'
   error.textContent = label + '的范围为 ' + invalid.min + ' 至 ' + invalid.max + unit + '。'
   for (const id of ['net','gross','expense']) el(id).textContent = '—'
   for (const id of ['paidPages','powerUse','capacity','running','idle']) el(id).textContent = ''
   el('busy').value = 0
   return
  }
  const {hours, speed, tasks, acceptance, activeW, idleW, price} =
   Object.fromEntries(inputs.map(input => [input.id, input.valueAsNumber]))
  // Compute whole-page limits in hundredths so an exact page isn't lost to floating-point rounding.
  const capacity = Math.floor(Math.round(hours*100) * Math.round(speed*100) * 60 / 10000)
  const pages = Math.min(tasks, capacity)
  const paid = Math.floor(pages * acceptance / 100)
  const busy = Math.min(hours, pages / (speed*60))
  const idle = Math.max(0, hours-busy)
  const kwh = (busy*activeW + idle*idleW) / 1000
  const gross = paid * 3  // Trial credit is three thousandths of one yuan per accepted page.
  const expense = Math.round(kwh * Math.round(price * 1000))
  el('net').textContent = money(gross-expense)
  el('net').dataset.loss = String(gross < expense)
  el('gross').textContent = money(gross)
  el('paidPages').textContent = number(paid) + ' 页 × 0.003 元'
  el('expense').textContent = money(expense)
  el('powerUse').textContent = number(kwh) + ' 度'
  el('capacity').textContent = '预计处理 ' + number(pages) + ' 页，上限 ' + number(capacity) + ' 页'
  el('busy').value = hours ? busy/hours : 0
  el('running').textContent = '解析 ' + duration(busy)
  el('idle').textContent = '待机 ' + duration(idle)
 }
 form.addEventListener('input', forecast)
 form.addEventListener('reset', () => requestAnimationFrame(forecast))
 form.addEventListener('submit', e => e.preventDefault())
 forecast()

 // A link from the technical guide may address an initially hidden OS panel.
 function selectLinkedSystem(){
  const match = location.hash.match(/^#(mac|windows|linux)-steps$/)
  if(!match)return
  selectDevice(match[1])
  el(match[1]+'-steps').scrollIntoView()
 }
 selectLinkedSystem()
 window.addEventListener('hashchange', selectLinkedSystem)

 const trial = document.getElementById('examples')
 function openLinkedTrial() {
  if (location.hash === '#examples') trial.open = true
 }
 openLinkedTrial()
 window.addEventListener('hashchange', openLinkedTrial)
 // Reopen the sample even if the visitor collapsed it without changing the URL.
 for (const link of document.querySelectorAll('a[href="#examples"]')) {
  link.addEventListener('click', () => { trial.open = true })
 }

 const sheets = trial.querySelectorAll('[data-sheet]')
 const text = document.getElementById('resultText')
 const scan = document.getElementById('scan')
 const fields = document.getElementById('fields')
 const inspections = [
  {text: text.textContent, device: '742619', power: '58.6 kW', status: '正常'},
  {text: document.getElementById('sheet2').content.textContent, device: '835267', power: '63.2 kW', status: '待复核'}
 ]
 for (const button of sheets) {
  button.addEventListener('click', () => {
   const page = Number(button.dataset.sheet)
   const record = inspections[page - 1]
   const {device, power, status} = record
   for (const item of sheets) item.setAttribute('aria-pressed', String(item === button))
   text.textContent = record.text
   scan.src = './sample/page-' + page + '.png'
   scan.alt = '第 ' + page + ' 页扫描件，设备 ' + device + '，输出功率 ' + power + '，运行状态' + status
   fields.textContent = ['第 ' + page + ' 页', device, power, status].join(' · ')
  })
 }
})()
