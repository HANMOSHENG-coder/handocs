'use strict';
(() => {
 const find = id => document.getElementById(id)
 const text = (id, value) => { find(id).textContent = value }
 const demos = document.querySelectorAll('section[data-mode]')
 const links = document.querySelectorAll('.switch a')
 function route() {
  const mode = location.hash === '#billing' ? 'billing' : 'delivery'
  for (const panel of demos) panel.hidden = panel.dataset.mode !== mode
  for (const link of links) {
   if (link.hash === '#' + mode) link.setAttribute('aria-current', 'page')
   else link.removeAttribute('aria-current')
  }
 }
 window.addEventListener('hashchange', route)
 route()

 for (const strip of document.querySelectorAll('[data-pages]')) {
  const count = Number(strip.dataset.pages)
  for (let i = 0; i < count; i++) strip.append(document.createElement('i'))
 }
 find('patch').onclick = () => {
  const complete = find('batch').classList.toggle('complete')
  text('batch-count', complete ? '2 / 2 份可取' : '1 / 2 份可取')
  text('second-count', complete ? '43 / 43 页' : '42 / 43 页')
  text('second-state', complete ? '可取件' : '缺 1 页')
  text('batch-total', complete ? '整批 107 页已齐' : '先取 64 页')
  text('batch-note', complete ? '工程 B 可取件。工程 A 保持原样，无需重新下载。' : '第二份暂不打包，等缺页补齐再交付。')
  text('patch', complete ? '重看缺页状态' : '模拟补齐 1 页')
 }
 find('review').onclick = () => {
  const adjusted = find('ledger').classList.toggle('adjusted')
  text('a-amount', adjusted ? '¥0.047' : '¥0.045')
  text('a-note', adjusted ? '已确认 · 两次回复分别调至 ¥0.046 和 ¥0.047' : '待核对 · 15 × ¥0.003')
  text('bill-total', adjusted ? '调整后合计 ¥0.089' : '合计 ¥0.087')
  text('bill-note', adjusted ? '原分成 ¥0.087，另加 ¥0.002。订单 B 仍待核对。' : '29 个有效页，未做调整。')
  text('review', adjusted ? '查看原始账单' : '查看异议处理结果')
 }
})()
