'use strict';
(() => {
  const manual = document.querySelector('.manual')
  const toc = manual.querySelector('#manual-nav')
  const toggle = manual.querySelector('#tocToggle')
  const search = manual.querySelector('#guideQuery')
  const results = manual.querySelector('#manual-results')
  const count = manual.querySelector('#guideCount')
  const chapters = Array.from(toc.querySelectorAll('a'), link => {
    const section = manual.querySelector(link.hash)
    const content = section.textContent.replace(/\s+/g, ' ').trim()
    return {
      link, section, content,
      terms: [link.textContent, section.dataset.keys, content].join(' ').toLowerCase(),
    }
  })

  function openToc(open) {
    manual.classList.toggle('toc-open', open)
    toggle.setAttribute('aria-expanded', String(open))
    toggle.textContent = open ? '收起目录' : '展开目录'
  }

  function updateActive() {
    const limit = document.querySelector('.site-head').offsetHeight + 48
    let active = chapters[0]
    for (const chapter of chapters) {
      if (chapter.section.getBoundingClientRect().top > limit) break
      active = chapter
    }
    for (const chapter of chapters) {
      if (chapter === active) chapter.link.setAttribute('aria-current', 'location')
      else chapter.link.removeAttribute('aria-current')
    }
  }

  function searchChapters() {
    const query = search.value.trim().toLowerCase()
    toc.hidden = Boolean(query)
    results.hidden = count.hidden = !query
    results.replaceChildren()
    if (!query) return

    const words = query.split(/\s+/)
    const hits = chapters.filter(chapter => words.every(word => chapter.terms.includes(word)))
    count.textContent = hits.length ? '找到 ' + hits.length + ' 个章节' : '没有匹配的章节，请换个关键词。'
    for (const {link, content} of hits) {
      const item = link.cloneNode(true)
      item.removeAttribute('aria-current')
      const excerpt = document.createElement('small')
      const at = content.toLowerCase().indexOf(words[0])
      if (at >= 0) {
        const start = Math.max(0, at - 10)
        const end = at + words[0].length
        const mark = document.createElement('mark')
        mark.textContent = content.slice(at, end)
        excerpt.append((start ? '…' : '') + content.slice(start, at), mark,
          content.slice(end, end + 24), content.length > end + 24 ? '…' : '')
      } else {
        excerpt.textContent = content.slice(0, 30) + '…'
      }
      item.append(excerpt)
      results.append(item)
    }
  }

  function clearSearch() {
    search.value = ''
    toc.hidden = false
    results.hidden = count.hidden = true
  }

  toggle.addEventListener('click', () => {
    clearSearch()
    openToc(!manual.classList.contains('toc-open'))
  })
  search.addEventListener('input', () => {
    openToc(false)
    searchChapters()
  })
  search.addEventListener('keydown', event => {
    if (event.isComposing) return
    if (event.key === 'Escape') clearSearch()
    if (event.key === 'Enter' && !results.hidden) results.querySelector('a')?.click()
  })
  for (const panel of [results, toc]) {
    panel.addEventListener('click', event => {
      if (!event.target.closest('a') || event.metaKey || event.ctrlKey || event.shiftKey) return
      clearSearch()
      openToc(false)
    })
  }

  for (const button of manual.querySelectorAll('[data-copy]')) {
    const text = document.getElementById(button.dataset.copy)
    const original = button.textContent
    let timer
    button.setAttribute('aria-live', 'polite')
    button.addEventListener('click', async () => {
      clearTimeout(timer)
      try {
        await navigator.clipboard.writeText(text.textContent.trim())
        button.textContent = '已复制'
      } catch {
        const selection = window.getSelection()
        const range = document.createRange()
        range.selectNodeContents(text)
        selection.removeAllRanges()
        selection.addRange(range)
        button.textContent = '已选中，请手动复制'
      }
      timer = setTimeout(() => {button.textContent = original}, 2800)
    })
  }

  manual.classList.add('manual-ready')
  if (search.value) searchChapters()
  let pending = false
  function scheduleUpdate() {
    if (pending) return
    pending = true
    requestAnimationFrame(() => {
      updateActive()
      pending = false
    })
  }
  window.addEventListener('scroll', scheduleUpdate, {passive: true})
  window.addEventListener('resize', scheduleUpdate)
  window.addEventListener('pageshow', scheduleUpdate)
  updateActive()
})()
