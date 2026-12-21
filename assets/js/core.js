/* Shared by every page: the bar and its phone menu, the language picker and language memory, and the forms. */
(function(){
  'use strict';
  var $=function(s,r){return (r||document).querySelector(s)};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
  var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;

  $$('[data-year]').forEach(function(e){e.textContent=String(new Date().getFullYear())});

  /* ---------- Languages ---------- */
  /* Remember a language picked by hand, and send first-time visitors to their own language once. */
  var FOLDERS={'fr-ca':'fr-ca/',fr:'fr/',es:'es/','es-es':'es/','es-419':'es-419/',pt:'pt-br/','pt-br':'pt-br/',de:'de/',it:'it/',nl:'nl/',
    sv:'sv/',pl:'pl/',tr:'tr/',ru:'ru/',id:'id/',hi:'hi/',ar:'ar/',ja:'ja/',ko:'ko/','zh-hans':'zh-hans/','zh-hant':'zh-hant/'};
  function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}
  function folderFor(tag){
    var base=tag.split('-')[0];
    if(FOLDERS[tag])return FOLDERS[tag];
    if(base==='zh')return /hant|-tw|-hk|-mo/.test(tag)?'zh-hant/':'zh-hans/';
    if(base==='es')return 'es-419/';   /* every Spanish outside Spain */
    if(base==='fr')return /-ca$/.test(tag)?'fr-ca/':'fr/';
    return FOLDERS[base]||null;
  }
  document.addEventListener('click',function(e){var a=e.target.closest('[data-lang]');if(a&&a.tagName==='A')store('revisit-lang',a.dataset.lang)});
  (function(){
    if(document.body.dataset.lang!=='en'||store('revisit-lang'))return;
    if(document.referrer&&document.referrer.indexOf(location.host)>-1)return;
    var prefs=navigator.languages||[navigator.language||'en'];
    for(var i=0;i<prefs.length;i++){
      var tag=String(prefs[i]).toLowerCase();
      if(tag.split('-')[0]==='en')return;
      var folder=folderFor(tag);
      if(folder){
        var file=location.pathname.split('/').pop()||'';
        location.replace(new URL(folder+file+location.search+location.hash,location.href).href);return;
      }
    }
  })();
  var langMenu=$('.bar .lang');
  if(langMenu){
    document.addEventListener('click',function(e){if(langMenu.open&&!e.target.closest('.lang'))langMenu.open=false});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&langMenu.open){langMenu.open=false;$('summary',langMenu).focus()}});
  }

  /* ---------- The bar and the phone menu ---------- */
  /* html.anim tells the stylesheet that GSAP is here and motion is welcome. */
  var gsap=window.gsap,motion=!!gsap&&!reduced,rtl=document.documentElement.dir==='rtl';
  if(motion)document.documentElement.classList.add('anim');
  var bar=$('#bar'),btn=$('.menu-btn'),menu=$('#menu');
  function solid(){if(bar)bar.classList.toggle('solid',window.scrollY>8)}
  window.addEventListener('scroll',solid,{passive:true});solid();

  /* The menu is a port of React Bits' Staggered Menu: two colour layers sweep in from the edge,
     the panel follows, then the links rise one after another while the icon turns into a cross.
     Without GSAP, or with reduced motion, it simply opens and closes. */
  var isOpen=false,openTl=null,closeTw=null;
  function parts(){
    return {layers:$$('.menu-layers i',menu),panel:$('.menu-panel',menu),items:$$('.mi',menu),rows:$$('li',menu),
      foot:$('.menu-foot',menu),icon:$('.mb-icon',btn),lines:$$('.mb-icon i',btn)};
  }
  function playOpen(){
    var m=parts(),off=rtl?-100:100,tl=gsap.timeline();
    if(closeTw){closeTw.kill();closeTw=null}
    gsap.set(m.items,{yPercent:140,rotate:rtl?-10:10});gsap.set(m.rows,{'--num':0});gsap.set(m.foot,{y:25,opacity:0});
    m.layers.forEach(function(el,i){tl.fromTo(el,{xPercent:off},{xPercent:0,duration:.5,ease:'power4.out'},i*.07)});
    var at=(m.layers.length-1)*.07+.08,dur=.65;
    tl.fromTo(m.panel,{xPercent:off},{xPercent:0,duration:dur,ease:'power4.out'},at);
    tl.to(m.items,{yPercent:0,rotate:0,duration:1,ease:'power4.out',stagger:{each:.1,from:'start'}},at+dur*.15);
    tl.to(m.rows,{'--num':1,duration:.6,ease:'power2.out',stagger:{each:.08,from:'start'}},at+dur*.15+.1);
    tl.to(m.foot,{y:0,opacity:1,duration:.55,ease:'power3.out'},at+dur*.4);
    gsap.to(m.lines[0],{y:0,rotate:0,duration:.3,ease:'power3.out',overwrite:true});
    gsap.to(m.lines[1],{y:0,rotate:90,duration:.3,ease:'power3.out',overwrite:true});
    gsap.to(m.icon,{rotate:225,duration:.8,ease:'power4.out',overwrite:true});
    openTl=tl;
  }
  function playClose(done){
    var m=parts(),off=rtl?-100:100;
    if(openTl){openTl.kill();openTl=null}
    closeTw=gsap.to(m.layers.concat([m.panel]),{xPercent:off,duration:.32,ease:'power3.in',overwrite:true,onComplete:done});
    gsap.to(m.icon,{rotate:0,duration:.35,ease:'power3.inOut',overwrite:true});
    gsap.to(m.lines[0],{y:-4,rotate:0,duration:.35,ease:'power3.inOut',overwrite:true});
    gsap.to(m.lines[1],{y:4,rotate:0,duration:.35,ease:'power3.inOut',overwrite:true});
  }
  function setMenu(open,instant){
    if(!menu||open===isOpen)return;
    isOpen=open;
    btn.setAttribute('aria-expanded',String(open));bar.classList.toggle('open',open);
    document.documentElement.style.overflow=open?'hidden':'';
    if(open){
      menu.hidden=false;
      if(motion)playOpen();
      var f=$('a',menu);if(f)f.focus({preventScroll:true});
    }else if(motion&&!instant){
      bar.classList.add('open');     /* the bar stays solid until the panel has left */
      playClose(function(){if(!isOpen){menu.hidden=true;bar.classList.remove('open')}});
    }else{
      if(motion)playClose(function(){});
      menu.hidden=true;
    }
  }
  if(btn)btn.addEventListener('click',function(){setMenu(!isOpen)});
  document.addEventListener('keydown',function(e){
    if(!isOpen)return;
    if(e.key==='Escape'){setMenu(false);btn.focus()}
    /* Keep Tab inside the menu and its close button while it covers the page. */
    if(e.key==='Tab'){
      var stops=[btn].concat($$('a',menu)),i=stops.indexOf(document.activeElement);
      if(i<0||(e.shiftKey&&i===0)||(!e.shiftKey&&i===stops.length-1)){e.preventDefault();stops[e.shiftKey?stops.length-1:0].focus()}
    }
  });
  document.addEventListener('click',function(e){if(isOpen&&e.target.closest('#menu a'))setMenu(false,true)});
  window.addEventListener('resize',function(){if(isOpen&&innerWidth>=960)setMenu(false,true)},{passive:true});
  window.addEventListener('pageshow',function(e){if(e.persisted&&isOpen)setMenu(false,true)});

  /* Marks the section you are reading in the bar: the last one whose top has passed the middle
     of the screen, and none while you're still above the first. */
  var navLinks=$$('.nav a[data-nav]');
  if(navLinks.length&&document.body.dataset.page==='home'){
    var secs=navLinks.map(function(a){return document.getElementById(a.dataset.nav)}),spyQueued=false;
    function spy(){
      spyQueued=false;
      var mid=innerHeight*.45,cur=null;
      secs.forEach(function(sec){if(sec&&sec.getBoundingClientRect().top<mid)cur=sec.id});
      navLinks.forEach(function(a){var on=a.dataset.nav===cur;a.classList.toggle('on',on);if(on)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')});
    }
    window.addEventListener('scroll',function(){if(!spyQueued){spyQueued=true;requestAnimationFrame(spy)}},{passive:true});
    spy();
  }

  /* ---------- Forms ---------- */
  /* The beta sign-up and the support note post to the app's relay (POST /feedback). When the
     relay allows this site (CORS), its answer is read, so a refusal (a missing message, too many
     notes) shows the error. When it doesn't, the browser still sends the post but hides the
     answer. Sending it again would make a duplicate, so instead a GET of the relay's front page checks it
     can be reached: if it can, the post got there too and counts as sent, as it did before CORS.
     Without JavaScript the form posts normally and the relay shows its own page. */
  function post(url,body){
    return fetch(url,{method:'POST',mode:'cors',body:body,headers:{'Accept':'application/json'}}).then(function(res){
      if(!res.ok)throw new Error('refused');
    },function(err){
      if(navigator.onLine===false)throw err;
      return fetch(new URL('/',url).href,{method:'GET',mode:'no-cors',cache:'no-store'}).then(function(){});
    });
  }
  $$('form[data-sending]').forEach(function(form){
    var msg=$('.form-msg',form),button=$('button[type=submit]',form),label=$('span',button),idle=label.textContent;
    var done=document.getElementById(form.id.replace('-form','-done'));
    function say(text,info){msg.textContent=text;msg.classList.toggle('info',!!info)}
    form.addEventListener('submit',function(e){
      e.preventDefault();
      if(!form.checkValidity()){form.reportValidity();return}
      if(location.protocol==='file:'){say(form.dataset.local,true);return}
      var data=new FormData(form),body=new URLSearchParams();
      var note=String(data.get('note')||'').trim();
      data.forEach(function(v,k){if(k!=='note')body.set(k,String(v).trim())});
      if(note)body.set('message',body.get('message')+'\n\n'+note);
      button.setAttribute('aria-busy','true');label.textContent=form.dataset.sending;say('');
      post(form.action,body).then(function(){
        form.hidden=true;if(done){done.hidden=false;done.focus()}
      },function(){say(form.dataset.fail)}).then(function(){button.removeAttribute('aria-busy');label.textContent=idle});
    });
  });

})();
