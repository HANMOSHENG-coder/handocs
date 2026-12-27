'use strict';
(() => {
 const one = selector => document.querySelector(selector)
 const formats = document.querySelectorAll('[data-format]')
 const hint = one('#formatHint')
 function choose(selected) {
   for (const button of formats) {
     button.setAttribute('aria-pressed', String(button === selected))
     document.getElementById(button.dataset.format).hidden = button !== selected
   }
   hint.textContent = selected.querySelector('small').textContent
 }
 for (const button of formats) button.onclick = () => choose(button)
 function selectFromHash() {
   choose(Array.from(formats).find(button => '#' + button.dataset.format === location.hash) || formats[0])
 }
 selectFromHash()
 window.addEventListener('hashchange', selectFromHash)

 // Only display the bundled synthetic documents. Even in typeset mode all OCR
 // text stays inert. Supported formatting is limited to headings and tables.
 function element(tag, value) {
   const item = document.createElement(tag)
   item.textContent = value
   return item
 }
 function typeset(text) {
   const root = document.createDocumentFragment()
   for (const block of text.trim().split(/\n{2,}/)) {
     const rows = block.split('\n')
     if (rows.length > 2 && /^\|[ |:-]+\|$/.test(rows[1])) {
       const table = document.createElement('table')
       rows.forEach((line, i) => {
         if (i === 1) return
         const row = table.insertRow()
         for (const cell of line.split('|').slice(1, -1)) {
           row.append(element(i === 0 ? 'th' : 'td', cell.trim()))
         }
       })
       root.append(table)
     } else if (/^#{1,3} /.test(block)) {
       root.append(element('h3', block.replace(/^#+ /,'')))
     } else {
       root.append(element('p', block))
     }
   }
   return root
 }
 const books = sampleBooks.map(book => ({
   id: book.id, pages: book.text.split(/^## 第 \d+ 页\n\n/m).slice(1)
 }))
 const selector = one('#book')
 const content = one('#manuscript')
 const pageNo = one('#pageNo')
 const source = one('#sourceMode')
 let page = 1, raw = false
 function render(n) {
   const book = books[selector.selectedIndex]
   page = Math.min(book.pages.length, Math.max(1, n))
   pageNo.value = String(page)
   one('#pageTotal').textContent = '/ ' + book.pages.length
   const label = '第 ' + page + ' 页'
   one('#bookLocation').textContent = book.id + '.md · ' + label
   one('#backPage').disabled = page === 1
   one('#nextPage').disabled = page === book.pages.length
   const body = book.pages[page-1]
   content.replaceChildren(raw ? element('pre', '## ' + label + '\n\n' + body) : typeset(body))
   content.scrollTop = 0
   content.scrollLeft = 0
   source.textContent = raw ? '查看排版' : '查看 Markdown'
 }
 selector.onchange = () => render(1)
 one('#backPage').onclick = () => render(page - 1)
 one('#nextPage').onclick = () => render(page + 1)
 pageNo.onfocus = () => pageNo.select()
 pageNo.onchange = () => render(/^\d+$/.test(pageNo.value) ? Number(pageNo.value) : page)
 pageNo.onkeydown = event => {
   if (event.key === 'Enter') pageNo.blur()
   if (event.key === 'Escape') { pageNo.value = String(page); pageNo.blur() }
 }
 source.onclick = () => { raw = !raw; render(page) }
 render(1)

 const notes = document.querySelectorAll('.note-index button')
 const excerpts = document.querySelectorAll('#excerpt > div')
 notes.forEach((button,index) => {
   button.onclick = () => notes.forEach((item,i) => {
     item.setAttribute('aria-pressed',String(i === index))
     excerpts[i].hidden = i !== index
   })
 })
})()
