'use strict';
const HanMotion = (() => {
  const clamp=x=>Math.max(0,Math.min(x,1))
  function ease(t,start,end){
    const x=clamp((t-start)/(end-start))
    return x*x*(3-2*x)
  }
  // A short damped arrival. The endpoint is exact, including on the loop seam.
  function pop(t,start,length,damping=.58){
    const x=clamp((t-start)/length)
    const a=x*10
    return 1-(Math.cos(a)+damping*Math.sin(a))*Math.exp(-a*damping)*(1-ease(x,.68,1))
  }
  function set(el,name,value){
    if(el.getAttribute(name)!==String(value))el.setAttribute(name,value)
  }
  function alpha(el,value){
    const a=clamp(value)
    set(el,'opacity',Math.round(a*1000)/1000)
    return a>0
  }
  const pose=(el,x=0,y=0,k=1,a=0,h=k)=>
    set(el,'transform',`translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${a.toFixed(2)}) scale(${k.toFixed(4)} ${h.toFixed(4)})`)

  function film(id,duration,initial,poster,build){
    const root=document.getElementById(id), svg=root.querySelector('svg')
    const control=root.querySelector('button'), label=root.getAttribute('aria-label')
    const reduce=matchMedia('(prefers-reduced-motion: reduce)')
    const mobile=matchMedia('(max-width:700px)')
    let paused=reduce.matches, time=paused?poster:initial, frame=0, last=0, visible=false
    let draw
    function compose(){
      draw=build(svg,mobile.matches)
      draw(time)
    }
    function step(now){
      if(last)time=(time+Math.min((now-last)/1000,.08))%duration
      last=now
      draw(time)
      frame=requestAnimationFrame(step)
    }
    function sync(){
      cancelAnimationFrame(frame)
      last=0
      control.dataset.paused=String(paused)
      control.setAttribute('aria-label',(paused?'播放':'暂停')+label)
      if(!paused && visible && !document.hidden)frame=requestAnimationFrame(step)
    }
    compose()
    control.hidden=false
    control.addEventListener('click',()=>{paused=!paused;sync()})
    reduce.addEventListener('change',()=>{
      if(reduce.matches){paused=true;time=poster;draw(time)}
      sync()
    })
    mobile.addEventListener('change',compose)
    document.addEventListener('visibilitychange',sync)
    new IntersectionObserver(([entry])=>{
      visible=entry.isIntersecting && entry.intersectionRatio>=.12
      sync()
    },{threshold:[0,.12]}).observe(svg)
    sync()
  }
  return {clamp,ease,pop,set,alpha,pose,film}
})()
