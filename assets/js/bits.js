/* Effects ported from React Bits (https://reactbits.dev, github.com/DavidHDev/react-bits) to plain
   JavaScript, since this site has no React. Each one keeps the original's behaviour and numbers
   and drops what the page doesn't use. They are exposed on window.Bits for home.js.

     splitText      Split Text      headings rise line by line as they come into view
     scrollReveal   Scroll Reveal   words sharpen and darken as you scroll through a paragraph
     scrollVelocity Scroll Velocity a marquee that speeds up and turns with the scroll
     spotlight      Spotlight Card  a soft light follows the pointer across a card
     countUp        Count Up        a number counts to its value

   (Blur Text is the hero headline, in site.css. Staggered Menu is the phone menu, in core.js.)

   React Bits is Copyright (c) 2026 David Haz, under the MIT + Commons Clause licence: free to use
   in a website, not to be sold or redistributed as components. See the README.

   One rule for all of them: nothing is hidden until the moment it is about to be animated, and
   only on a visitor who is scrolling. A page that is printed, captured whole, or read with
   reduced motion or without scripts shows everything as it is. */
(function(){
  'use strict';
  var gsap=window.gsap,ST=window.ScrollTrigger,Split=window.SplitText;
  var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var on=!!(gsap&&ST)&&!reduced;
  if(gsap&&ST)gsap.registerPlugin(ST);
  if(gsap&&Split)gsap.registerPlugin(Split);
  var clamp01=function(v){return v<0?0:v>1?1:v};

  /* ---------- Split Text ---------- */
  /* The original splits with GSAP's SplitText and plays { opacity 0, y 40 } to { opacity 1, y 0 }
     with power3.out and a stagger, once, on a ScrollTrigger. This uses its 'lines' split with a
     mask, so each line rises out of its own clip. The heading is split and hidden when its top
     reaches the bottom of the screen (nothing of it shows yet) and plays a moment later. */
  function splitText(el,opts){
    if(!on||!Split)return;
    opts=opts||{};
    var split=null,played=false;
    function arm(){
      if(split||played)return;
      el.classList.add('pre');
      split=new Split(el,{type:'lines',mask:'lines',linesClass:'split-line'});
      gsap.set(split.lines,{yPercent:108,willChange:'transform'});
    }
    function play(){
      if(played)return;
      arm();played=true;
      gsap.to(split.lines,{yPercent:0,duration:opts.duration||1,ease:opts.ease||'power3.out',stagger:(opts.delay||90)/1000,
        onComplete:function(){split.revert();split=null}});
      el.classList.add('in');
    }
    ST.create({trigger:el,start:'top bottom',once:true,onEnter:arm});
    ST.create({trigger:el,start:'top 90%',once:true,onEnter:play});
  }

  /* ---------- Scroll Reveal ---------- */
  /* Each word starts at baseOpacity with a blur and clears as the paragraph crosses the screen:
     word i is at t = clamp((progress * total - i * stagger) / span), as in the original's scrub
     mode ('fade' effect, SCRUB_SPAN 0.5, stagger 0.05, blur 4px, base opacity 0.1). Words that are
     links or bold keep their tags. */
  function scrollReveal(el,opts){
    if(!on)return;
    opts=opts||{};
    var base=opts.baseOpacity==null?.1:opts.baseOpacity,blur=opts.blurStrength==null?4:opts.blurStrength,gap=opts.stagger||.05,span=.5;
    var pieces=[];
    (function wrap(node){
      Array.prototype.slice.call(node.childNodes).forEach(function(n){
        if(n.nodeType===1){wrap(n);return}
        if(n.nodeType!==3||!n.nodeValue.trim())return;
        var frag=document.createDocumentFragment();
        n.nodeValue.split(/(\s+)/).forEach(function(tok){
          if(!tok)return;
          if(!tok.trim()){frag.appendChild(document.createTextNode(tok));return}
          var w=document.createElement('span');w.className='rv-w';w.textContent=tok;frag.appendChild(w);pieces.push(w);
        });
        node.replaceChild(frag,n);
      });
    })(el);
    if(!pieces.length)return;
    var total=span+Math.max(0,pieces.length-1)*gap,last=[];
    function render(p){
      var at=p*total;
      pieces.forEach(function(w,i){
        var t=p<=0?1:clamp01((at-i*gap)/span);     /* below the screen: left as it is */
        if(t===last[i])return;
        last[i]=t;
        w.style.opacity=t>=1?'':(base+(1-base)*t).toFixed(3);
        w.style.filter=blur&&t<1?'blur('+(blur*(1-t)).toFixed(2)+'px)':'';
      });
    }
    ST.create({trigger:el,start:function(){return 'top bottom-='+Math.round(.2*Math.min(el.offsetHeight,innerHeight))},
      end:opts.end||'clamp(bottom 74%)',scrub:true,onUpdate:function(self){render(self.progress)},onRefresh:function(self){render(self.progress)}});
  }

  /* ---------- Scroll Velocity ---------- */
  /* A row moves at its base velocity (px a second). The page's scroll velocity, smoothed by a
     spring (damping 50, stiffness 400), is mapped 0..1000 px/s to a factor 0..5 that is added to
     the speed, and its sign sets the direction, as in the original. The row's content is
     repeated to fill the screen and wraps by one copy's width. It only runs while on screen. */
  function scrollVelocity(root,opts){
    if(!on)return;
    opts=opts||{};
    var rows=Array.prototype.slice.call(root.querySelectorAll('.mq-row')).map(function(row){
      var track=row.querySelector('.mq-track'),copy=track.firstElementChild;
      return {track:track,copy:copy,base:+row.dataset.velocity||50,x:0,dir:1,w:0,n:1};
    });
    function measure(){
      rows.forEach(function(r){
        r.w=r.copy.getBoundingClientRect().width;
        if(!r.w)return;
        var need=Math.ceil(innerWidth/r.w)+1;
        while(r.n<need){var c=r.copy.cloneNode(true);c.setAttribute('aria-hidden','true');r.track.appendChild(c);r.n++}
      });
    }
    var damping=opts.damping||50,stiffness=opts.stiffness||400;
    var lastY=scrollY,lastT=0,vel=0,sv=0,svv=0,raf=0,visible=false;
    function tick(t){
      raf=0;
      if(!visible)return;
      var dt=lastT?Math.min(64,t-lastT)/1000:0;lastT=t;
      if(dt>0){
        var y=scrollY;vel=(y-lastY)/dt;lastY=y;
        /* the spring that smooths the scroll velocity, in small steps so it stays stable */
        for(var k=0,h=dt/4;k<4;k++){svv+=(stiffness*(vel-sv)-damping*svv)*h;sv+=svv*h}
        var vf=sv/1000*5;
        rows.forEach(function(r){
          if(!r.w)return;
          var move=r.dir*r.base*dt;
          if(vf<0)r.dir=-1;else if(vf>0)r.dir=1;
          move+=r.dir*move*vf;
          r.x=((r.x+move)%r.w-r.w)%r.w;       /* wrap into (-w, 0] */
          r.track.style.transform='translate3d('+r.x.toFixed(2)+'px,0,0)';
        });
      }
      raf=requestAnimationFrame(tick);
    }
    measure();
    addEventListener('resize',measure,{passive:true});
    new IntersectionObserver(function(es){
      visible=es[0].isIntersecting;
      if(visible&&!raf){lastT=0;lastY=scrollY;raf=requestAnimationFrame(tick)}
    },{rootMargin:'100px 0px'}).observe(root);
  }

  /* ---------- Spotlight Card ---------- */
  /* A light and a lit edge follow the pointer over a card, easing toward it (smoothing 0.3) and
     fading in as it comes within `proximity` px, as in the original; pressing makes it flare. It
     is only set up for a mouse or trackpad. The falloff is the original's: a soft core, then a
     smoothstep-to-gaussian tail. */
  function falloff(rgb,softness){
    var soft=clamp01(softness),core=Math.pow(1-soft,1.5)*.85,list=['rgba('+rgb+',1) 0%'];
    for(var i=0;i<=14;i++){
      var t=core+(1-core)*i/14,g=(t-core)/(1-core),smooth=1-g*g*(3-2*g),glow=Math.exp(-4.6*g*g)*(1-Math.pow(g,6));
      list.push('rgba('+rgb+','+(smooth+(glow-smooth)*soft).toFixed(4)+') '+(t*100).toFixed(2)+'%');
    }
    return list.join(', ');
  }
  function spotlight(cards,opts){
    if(reduced||!matchMedia('(hover: hover) and (pointer: fine)').matches||!cards.length)return;
    opts=opts||{};
    var size=opts.spotlightSize||340,intensity=opts.intensity==null?.5:opts.intensity,border=opts.borderGlow==null?.9:opts.borderGlow;
    var proximity=opts.proximity==null?80:opts.proximity,smoothing=opts.smoothing==null?.3:opts.smoothing;
    var fill=falloff(opts.color||'226,242,74',.7),edge=falloff(opts.edgeColor||'17,17,17',1);
    var pointer={x:0,y:0,active:false},states=[];
    cards.forEach(function(root){
      var light=document.createElement('span'),rim=document.createElement('span');
      light.className='spot-light';rim.className='spot-edge';light.setAttribute('aria-hidden','true');rim.setAttribute('aria-hidden','true');
      root.insertBefore(light,root.firstChild);root.appendChild(rim);
      states.push({root:root,light:light,rim:rim,x:0,y:0,presence:0,flare:0,pressed:false,raf:0,last:0});
    });
    function tick(s,now){
      s.raf=0;
      var dt=Math.min(.05,Math.max(.001,(now-s.last)/1000));s.last=now;
      var rect=s.root.getBoundingClientRect(),tx=s.x,ty=s.y,target=0;
      if(pointer.active){
        tx=pointer.x-rect.left;ty=pointer.y-rect.top;
        var gap=Math.hypot(Math.max(0,-tx,tx-rect.width),Math.max(0,-ty,ty-rect.height));
        if(gap===0)target=1;else if(proximity>0)target=Math.pow(Math.max(0,1-gap/proximity),2);
      }
      if(s.presence<.02&&target>0){s.x=tx;s.y=ty}
      var follow=smoothing===0?1:1-Math.exp(-dt/(.015+smoothing*.22));
      s.x+=(tx-s.x)*follow;s.y+=(ty-s.y)*follow;
      s.presence+=(target-s.presence)*(1-Math.exp(-dt/(target>s.presence?.1:.32)));
      if(Math.abs(target-s.presence)<.002)s.presence=target;
      var press=s.pressed?1:0;
      s.flare+=(press-s.flare)*(1-Math.exp(-dt/(press?.05:.28)));
      if(Math.abs(press-s.flare)<.002)s.flare=press;
      var sz=size*(1+.2*s.flare),boost=1+.7*s.flare,at=' at '+s.x.toFixed(1)+'px '+s.y.toFixed(1)+'px, ';
      s.light.style.background='radial-gradient(circle '+sz.toFixed(1)+'px'+at+fill+')';
      s.rim.style.background='radial-gradient(circle '+(sz*.6).toFixed(1)+'px'+at+edge+')';
      s.light.style.opacity=String(Math.min(1,s.presence*intensity*boost));
      s.rim.style.opacity=String(Math.min(1,s.presence*border*boost));
      var moving=Math.abs(tx-s.x)>.1||Math.abs(ty-s.y)>.1;
      if(moving||s.presence!==target||s.flare!==press)wake(s);
    }
    function wake(s){if(!s.raf){s.last=performance.now();s.raf=requestAnimationFrame(function(t){tick(s,t)})}}
    function near(s){
      if(s.presence>0)return true;
      var r=s.root.getBoundingClientRect();
      return pointer.x>r.left-proximity&&pointer.x<r.right+proximity&&pointer.y>r.top-proximity&&pointer.y<r.bottom+proximity;
    }
    function wakeNear(){states.forEach(function(s){if(near(s))wake(s)})}
    addEventListener('pointermove',function(e){if(e.pointerType==='touch')return;pointer.x=e.clientX;pointer.y=e.clientY;pointer.active=true;wakeNear()},{passive:true});
    document.addEventListener('pointerout',function(e){if(!e.relatedTarget){pointer.active=false;states.forEach(function(s){if(s.presence>0)wake(s)})}});
    addEventListener('scroll',function(){if(pointer.active)wakeNear()},{passive:true});
    states.forEach(function(s){
      s.root.addEventListener('pointerdown',function(){s.pressed=true;wake(s)});
    });
    addEventListener('pointerup',function(){states.forEach(function(s){if(s.pressed){s.pressed=false;wake(s)}})});
  }

  /* ---------- Count Up ---------- */
  /* The original's 'count' mode: the value eases from one number to another (easeOut, the curve
     cubic-bezier(.33, 1, .68, 1)) and is written through a formatter on every frame. */
  function bezier(x1,y1,x2,y2){
    var cx=3*x1,bx=3*(x2-x1)-cx,ax=1-cx-bx,cy=3*y1,by=3*(y2-y1)-cy,ay=1-cy-by;
    return function(x){
      var t=x;
      for(var i=0;i<6;i++){var f=((ax*t+bx)*t+cx)*t-x,d=(3*ax*t+2*bx)*t+cx;if(Math.abs(f)<1e-5||!d)break;t-=f/d}
      return ((ay*t+by)*t+cy)*t;
    };
  }
  var easeOut=bezier(.33,1,.68,1);
  function countUp(el,opts){
    var from=opts.from||0,to=opts.to,fmt=opts.format||function(n){return String(Math.round(n))},dur=(opts.duration==null?2:opts.duration)*1000;
    cancelAnimationFrame(el._count||0);
    if(reduced||dur<=0||from===to){el.textContent=fmt(to);return}
    var t0=performance.now();
    (function step(t){
      var p=clamp01((t-t0)/dur);
      el.textContent=fmt(p>=1?to:from+(to-from)*easeOut(p));
      if(p<1)el._count=requestAnimationFrame(step);
    })(t0);
  }

  window.Bits={on:on,splitText:splitText,scrollReveal:scrollReveal,scrollVelocity:scrollVelocity,spotlight:spotlight,countUp:countUp};
})();
