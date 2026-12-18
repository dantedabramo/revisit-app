/* Shared by every page: the bar and its menu, the language picker, language memory and scroll reveals. */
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

  /* ---------- The bar ---------- */
  var bar=$('#bar'),btn=$('.menu-btn'),menu=$('#menu');
  function solid(){if(bar)bar.classList.toggle('solid',window.scrollY>12)}
  window.addEventListener('scroll',solid,{passive:true});solid();
  function setMenu(open){
    if(!menu)return;
    btn.setAttribute('aria-expanded',String(open));bar.classList.toggle('open',open);menu.hidden=!open;
    if(open){var f=$('a',menu);if(f)f.focus()}
  }
  if(btn)btn.addEventListener('click',function(){setMenu(btn.getAttribute('aria-expanded')!=='true')});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&btn&&btn.getAttribute('aria-expanded')==='true'){setMenu(false);btn.focus()}});
  document.addEventListener('click',function(e){if(menu&&!menu.hidden&&e.target.closest('#menu a'))setMenu(false)});
  window.addEventListener('resize',function(){if(menu&&!menu.hidden&&innerWidth>=960)setMenu(false)},{passive:true});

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

  /* ---------- Reveals ---------- */
  /* Things slide in once as they reach the screen. Without IntersectionObserver, or with reduced
     motion, everything is simply shown. */
  var targets=$$('.reveal, .mk-sweep, .hero-stage');
  if(reduced||!window.IntersectionObserver){targets.forEach(function(el){el.classList.add('in')})}
  else{
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{rootMargin:'0px 0px -8% 0px',threshold:.05});
    targets.forEach(function(el){io.observe(el)});
  }
})();
