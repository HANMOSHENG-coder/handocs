'use strict';
(() => {
 const header=document.querySelector('.site-head')
 const map=[['home','首页','index'],['project','批量解析','project'],['partner','提供算力','partner'],['enterprise','企业方案','enterprise'],['guide','技术文档','guide']]
 const active=header.dataset.page
 const action='<a class="repo" href="https://github.com/HANMOSHENG-coder/handocs" aria-label="GitHub 项目" target="_blank" rel="noreferrer"><svg width="21" height="21" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .7a11.6 11.6 0 0 0-3.67 22.6c.58.11.79-.25.79-.56v-2.16c-3.23.71-3.91-1.37-3.91-1.37-.53-1.35-1.29-1.7-1.29-1.7-1.06-.72.08-.71.08-.71 1.17.08 1.78 1.2 1.78 1.2 1.04 1.78 2.72 1.27 3.38.97.1-.75.4-1.27.74-1.56-2.58-.3-5.29-1.29-5.29-5.74 0-1.27.45-2.3 1.19-3.12-.12-.3-.52-1.48.11-3.08 0 0 .97-.31 3.19 1.19a11.09 11.09 0 0 1 5.81 0c2.21-1.5 3.19-1.19 3.19-1.19.64 1.6.24 2.78.12 3.08.74.82 1.19 1.85 1.19 3.12 0 4.46-2.72 5.44-5.31 5.73.42.36.79 1.07.79 2.16v3.18c0 .32.2.68.8.56A11.6 11.6 0 0 0 12 .7Z"/></svg><span>GitHub</span></a>'
 header.innerHTML='<div class="site-bar"><a href="./index.html" class="site-logo" aria-label="HanDocs 首页"><img src="./brand.svg" width="32" height="32" alt="">HanDocs</a>'+
  '<nav class="site-nav" id="navMain" aria-label="主导航">'+map.map(([id,label,file])=>'<a href="./'+file+'.html"'+(active===id?' aria-current="page"':'')+'>'+label+'</a>').join('')+'</nav>'+
  '<div class="site-actions">'+action+
  '<button class="site-menu" aria-label="导航菜单" aria-controls="navMain" aria-expanded="false"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 6h20M2 12h20M2 18h20" fill="none" stroke="currentColor" stroke-width="1.8"/></svg></button></div></div>'
 const menu=header.querySelector('.site-menu'),nav=header.querySelector('#navMain')
 function open(show){menu.setAttribute('aria-expanded',String(show));nav.classList.toggle('open',show)}
 menu.onclick=()=>open(!nav.classList.contains('open'))
 document.addEventListener('click',e=>{if(!menu.contains(e.target))open(false)})
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){open(false);menu.focus()}})
 header.addEventListener('focusout',e=>{if(!header.contains(e.relatedTarget))open(false)})
 matchMedia('(max-width:790px)').addEventListener('change',()=>open(false))
 if(active==='home')return
 const footer=document.createElement('footer')
 footer.className='site-foot'
 if(active==='enterprise'){
  footer.innerHTML='<div class="wrap site-end"><span>© HanDocs 企业私有集群</span><nav aria-label="更多信息"><a href="#preview">工作台实拍</a><a href="#download">下载安装</a><a href="./guide.html#enterprise">企业使用指南</a><a href="#trust">资料权限</a><a href="https://github.com/HANMOSHENG-coder/handocs" target="_blank" rel="noreferrer">GitHub ↗</a></nav></div>'
  document.body.append(footer)
  return
 }
 footer.innerHTML='<div class="wrap site-end"><span>© HanDocs　·　邀请内测</span><nav aria-label="更多信息"><a href="./guide.html#customer">客户指南</a><a href="./guide.html#skill">CLI 与 Skill</a><a href="./guide.html#windows">设备接入指南</a><a href="./guide.html#submit">隐私与授权</a><a href="https://github.com/HANMOSHENG-coder/handocs" target="_blank" rel="noreferrer">GitHub ↗</a></nav></div>'
 document.body.append(footer)
})()
