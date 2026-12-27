'use strict';
(() => {
 const header=document.querySelector('.site-head')
 const map=[['home','首页','index'],['project','批量解析','project'],['partner','提供算力','partner'],['guide','技术文档','guide']]
 const active=header.dataset.page
 header.innerHTML='<div class="site-bar"><a href="./index.html" class="site-logo" aria-label="HanDocs 首页"><img src="./brand.svg" width="32" height="32" alt="">HanDocs</a>'+
  '<nav class="site-nav" id="navMain" aria-label="主导航">'+map.map(([id,label,file])=>'<a href="./'+file+'.html"'+(active===id?' aria-current="page"':'')+'>'+label+'</a>').join('')+'</nav>'+
  '<div class="site-actions"><a class="site-proof" href="'+(active==='home'?'':'./index.html')+'#examples">试单实测 <span>↗</span></a>'+
  '<button class="site-menu" aria-label="导航菜单" aria-controls="navMain" aria-expanded="false"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 6h20M2 12h20M2 18h20" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button></div></div>'
 const menu=header.querySelector('.site-menu'),nav=header.querySelector('#navMain')
 function open(show){menu.setAttribute('aria-expanded',String(show));nav.classList.toggle('open',show)}
 menu.onclick=()=>open(!nav.classList.contains('open'))
 document.addEventListener('click',e=>{if(!menu.contains(e.target))open(false)})
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){open(false);menu.focus()}})
 header.addEventListener('focusout',e=>{if(!header.contains(e.relatedTarget))open(false)})
 matchMedia('(max-width:790px)').addEventListener('change',()=>open(false))
 const footer=document.createElement('footer')
 footer.className='site-foot'
 footer.innerHTML='<div class="wrap site-end"><span>© HanDocs　·　邀请内测</span><nav aria-label="更多信息"><a href="./guide.html#customer">客户指南</a><a href="./guide.html#windows">联测指南</a><a href="./index.html#privacy">隐私与授权</a><a href="https://github.com/HANMOSHENG-coder/handocs" target="_blank" rel="noreferrer">GitHub ↗</a></nav></div>'
 document.body.append(footer)
})()
