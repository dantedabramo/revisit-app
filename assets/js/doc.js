/* Support, privacy and terms. Everything here adds to a page that already reads top to bottom
   without it: the contents list follows the section being read (and folds into a strip under
   the bar on a phone), headings give out a link to themselves, the data picture runs only while
   it's on screen, and the Print button prints. */
(function(){
  'use strict';
  var d=document,root=d.documentElement;
  var $=function(s,r){return (r||d).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||d).querySelectorAll(s))};
  var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var IO='IntersectionObserver' in window;

  /* ---------- Jumping to a section moves keyboard focus there and marks it for a moment ---------- */
  function mark(id){
    var el=id&&d.getElementById(id);
    if(!el)return;
    var h=$('h3',el)||$('h2',el)||el;
    h.tabIndex=-1;h.focus({preventScroll:true});
    el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');
  }
  if(location.hash)mark(location.hash.slice(1));

  /* ---------- Print ---------- */
  $$('[data-print]').forEach(function(b){
    if(!window.print)return;
    b.hidden=false;
    b.addEventListener('click',function(){window.print()});
  });

  /* ---------- A heading's link copies the address of its section ---------- */
  d.addEventListener('click',function(e){
    var a=e.target.closest('.anchor');
    if(!a)return;
    var url=location.href.split('#')[0]+a.hash;
    if(navigator.clipboard&&navigator.clipboard.writeText){
      e.preventDefault();
      history.replaceState(null,'',a.hash);
      navigator.clipboard.writeText(url).then(function(){
        a.classList.add('ok');
        setTimeout(function(){a.classList.remove('ok')},1600);
      },function(){location.hash=a.hash});
    }
  });

  /* ---------- Contents ---------- */
  var toc=$('[data-toc]');
  if(toc){
    var side=toc.parentNode,btn=$('.toc-btn',toc),cur=$('.toc-cur',toc),list=$('ol',toc);
    var links=$$('a',list),label=cur?cur.textContent:'';
    var targets=links.map(function(a){return d.getElementById(a.hash.slice(1))});
    var narrow=matchMedia('(max-width: 1023px)');
    var active=-1;

    /* "4  iCloud sync": the number, a gap, the title. */
    function name(a){
      var n=a.firstElementChild,t=a.lastElementChild;
      var num=n&&!n.firstElementChild?n.textContent:'';
      return (num?num+'\u2002':'')+(t?t.textContent:a.textContent);
    }
    function close(){toc.classList.remove('open');if(btn)btn.setAttribute('aria-expanded','false')}
    function fold(){
      /* The strip is only for narrow screens; on a wide one the list is always open beside the text. */
      var on=narrow.matches;
      side.classList.toggle('fold',on);
      if(btn)btn.hidden=!on;
      if(!on)close();
    }
    fold();
    if(narrow.addEventListener)narrow.addEventListener('change',fold);else if(narrow.addListener)narrow.addListener(fold);

    if(btn)btn.addEventListener('click',function(){
      var open=!toc.classList.contains('open');
      toc.classList.toggle('open',open);
      btn.setAttribute('aria-expanded',String(open));
    });
    d.addEventListener('click',function(e){
      var a=e.target.closest('.toc a');
      if(a){close();setTimeout(function(){mark(a.hash.slice(1))},0);return}
      if(!e.target.closest('.toc'))close();
    });
    d.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&toc.classList.contains('open')){close();if(btn)btn.focus()}
    });

    /* Which section is being read: the last one whose top has passed a line a third of the way down. */
    function spy(){
      var line=Math.min(window.innerHeight*0.33,260),now=-1;
      for(var i=0;i<targets.length;i++){
        if(targets[i]&&targets[i].getBoundingClientRect().top<=line)now=i;
      }
      if(now!==active){
        if(active>-1)links[active].removeAttribute('aria-current');
        active=now;
        if(now>-1){
          links[now].setAttribute('aria-current','true');
          if(!side.classList.contains('fold')&&links[now].scrollIntoView&&side.scrollHeight>side.clientHeight){
            var r=links[now].getBoundingClientRect(),s=side.getBoundingClientRect();
            if(r.top<s.top||r.bottom>s.bottom)side.scrollTop+=r.top-s.top-s.height/2;
          }
        }
        if(cur)cur.textContent=now>-1?name(links[now]):label;
      }
      /* The reading line, for browsers that can't tie it to scrolling in CSS. */
      if(!cssScroll){
        var max=root.scrollHeight-window.innerHeight;
        toc.style.setProperty('--read',max>0?Math.min(1,window.scrollY/max).toFixed(4):'0');
      }
    }
    var cssScroll=window.CSS&&CSS.supports&&CSS.supports('animation-timeline: scroll()');
    var ticking=false;
    function onScroll(){
      if(ticking)return;ticking=true;
      requestAnimationFrame(function(){ticking=false;spy()});
    }
    window.addEventListener('scroll',onScroll,{passive:true});
    window.addEventListener('resize',onScroll);
    spy();
  }

  /* ---------- The data picture: its dots move only while it's on screen ---------- */
  var flow=$('[data-flow]');
  if(flow&&IO&&!reduced){
    new IntersectionObserver(function(es){
      es.forEach(function(e){flow.classList.toggle('live',e.isIntersecting)});
    },{threshold:0.2}).observe(flow);
  }

  /* ---------- Cards rise into view (only where CSS can't do it by itself) ---------- */
  var cssView=window.CSS&&CSS.supports&&CSS.supports('animation-timeline: view()');
  var rv=$$('[data-rv]');
  if(rv.length&&IO&&!reduced&&!cssView){
    root.classList.add('rv');
    var seen=new IntersectionObserver(function(es){
      es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');seen.unobserve(e.target)}});
    },{rootMargin:'0px 0px -8% 0px'});
    rv.forEach(function(el){seen.observe(el)});
    /* Never leave anything hidden: if the observer hasn't spoken after a while, show it all. */
    setTimeout(function(){rv.forEach(function(el){
      var r=el.getBoundingClientRect();
      if(r.top<window.innerHeight)el.classList.add('in');
    })},1200);
    window.addEventListener('beforeprint',function(){rv.forEach(function(el){el.classList.add('in')})});
  }
})();
