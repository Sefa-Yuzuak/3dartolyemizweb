(function(){
  "use strict";

  /* Sticky header shadow */
  var header = document.querySelector(".site-header");
  if(header){
    var onScroll = function(){
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, {passive:true});
  }

  /* Mobile menu: open/close, focus trap, Esc */
  var burger = document.querySelector(".hamburger");
  var menu = document.querySelector(".mobile-menu");
  if(burger && menu){
    var lastFocused = null;

    var getFocusable = function(){
      return Array.prototype.slice.call(
        menu.querySelectorAll('a[href], button:not([disabled])')
      );
    };

    var openMenu = function(){
      lastFocused = document.activeElement;
      menu.classList.add("is-open");
      menu.hidden = false;
      burger.setAttribute("aria-expanded", "true");
      document.body.style.overflow = "hidden";
      var f = getFocusable();
      if(f.length) f[0].focus();
      document.addEventListener("keydown", onKeydown);
    };

    var closeMenu = function(){
      menu.classList.remove("is-open");
      burger.setAttribute("aria-expanded", "false");
      document.body.style.overflow = "";
      document.removeEventListener("keydown", onKeydown);
      setTimeout(function(){ menu.hidden = true; }, 250);
      if(lastFocused) lastFocused.focus();
    };

    var onKeydown = function(e){
      if(e.key === "Escape"){ closeMenu(); return; }
      if(e.key === "Tab"){
        var f = getFocusable();
        if(!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if(e.shiftKey && document.activeElement === first){
          e.preventDefault(); last.focus();
        } else if(!e.shiftKey && document.activeElement === last){
          e.preventDefault(); first.focus();
        }
      }
    };

    burger.addEventListener("click", function(){
      var expanded = burger.getAttribute("aria-expanded") === "true";
      expanded ? closeMenu() : openMenu();
    });
    menu.querySelectorAll("a").forEach(function(a){
      a.addEventListener("click", closeMenu);
    });
    var closeBtn = menu.querySelector(".mobile-menu-close");
    if(closeBtn) closeBtn.addEventListener("click", closeMenu);
  }

  /* Reveal on scroll */
  var reveals = document.querySelectorAll(".reveal");
  if("IntersectionObserver" in window && reveals.length){
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(entry, i){
        if(entry.isIntersecting){
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, {threshold:0.15, rootMargin:"0px 0px -40px 0px"});
    reveals.forEach(function(el, i){
      el.style.transitionDelay = (i % 6) * 60 + "ms";
      io.observe(el);
    });
  } else {
    reveals.forEach(function(el){ el.classList.add("is-visible"); });
  }

  /* KPI counters: count up from 0 when scrolled into view */
  var statNums = document.querySelectorAll(".stat-num");
  if(statNums.length){
    var animateCount = function(el){
      var target = parseInt(el.getAttribute("data-target"), 10) || 0;
      var suffix = el.getAttribute("data-suffix") || "";
      var duration = 1400;
      var start = null;
      var step = function(ts){
        if(start === null) start = ts;
        var progress = Math.min((ts - start) / duration, 1);
        var eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target).toLocaleString("tr-TR") + suffix;
        if(progress < 1) requestAnimationFrame(step);
        else el.textContent = target.toLocaleString("tr-TR") + suffix;
      };
      requestAnimationFrame(step);
    };
    if("IntersectionObserver" in window){
      var statIo = new IntersectionObserver(function(entries){
        entries.forEach(function(entry){
          if(entry.isIntersecting){
            animateCount(entry.target);
            statIo.unobserve(entry.target);
          }
        });
      }, {threshold:0.4});
      statNums.forEach(function(el){ statIo.observe(el); });
    } else {
      statNums.forEach(function(el){
        el.textContent = (el.getAttribute("data-target") || "0") + (el.getAttribute("data-suffix") || "");
      });
    }
  }

})();

/* TikTok gomusu yalnizca istekle. Olculdu (PSI 13.09.2026): otomatik gomu ana sayfayi
   207 istek / 28 MB, TBT 1.060 ms yapiyordu. Kart yerel kapak; dugmeye basilinca
   blockquote + embed.js eklenir, TikTok kendi iframe'ini kurar. */
(function(){
  var kartlar = document.querySelectorAll(".tt-kart[data-tiktok]");
  if(!kartlar.length) return;
  function yukle(k){
    var kap = document.createElement("div");
    kap.className = "video-embed-ic";
    var bq = document.createElement("blockquote");
    bq.className = "tiktok-embed";
    bq.setAttribute("cite", k.dataset.tiktok);
    bq.setAttribute("data-video-id", k.dataset.videoId);
    bq.style.cssText = "max-width:325px;min-width:220px;margin-inline:auto;";
    bq.innerHTML = '<section><a target="_blank" href="https://www.tiktok.com/@3dartolyemiz?refer=creator_embed" rel="noopener">@3dartolyemiz</a></section>';
    kap.appendChild(bq);
    k.replaceWith(kap);
    var s = document.createElement("script");
    s.src = "https://www.tiktok.com/embed.js";
    s.async = true;
    document.body.appendChild(s);
  }
  kartlar.forEach(function(k){ k.addEventListener("click", function(){ yukle(k); }); });
})();

/* YouTube Shorts: iframe yalnizca istekle (yerel olcum: 5 gomu 4,5 MB / 84 istek). */
(function(){
  var kartlar = document.querySelectorAll(".yt-kart[data-yt]");
  kartlar.forEach(function(k){
    k.addEventListener("click", function(){
      var f = document.createElement("iframe");
      f.src = "https://www.youtube-nocookie.com/embed/" + k.dataset.yt + "?autoplay=1&playsinline=1";
      f.title = "3dartolyemiz YouTube Shorts";
      f.setAttribute("allow", "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture");
      f.setAttribute("allowfullscreen", "");
      k.replaceWith(f);
    });
  });
})();

/* Atolye klipleri: sessiz, dongulu; yalniz ekrandayken oynar (preload=none). */
(function(){
  var klipler = document.querySelectorAll("video.klip");
  if(!klipler.length || !("IntersectionObserver" in window)) return;
  if(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches){
    klipler.forEach(function(v){ v.setAttribute("controls", ""); });
    return;
  }
  var io = new IntersectionObserver(function(girdiler){
    girdiler.forEach(function(g){
      if(g.isIntersecting){ var p = g.target.play(); if(p && p.catch){ p.catch(function(){}); } }
      else { g.target.pause(); }
    });
  }, {threshold: 0.35});
  klipler.forEach(function(v){ io.observe(v); });
})();

/* Harita: Google iframe'i yalniz istekle (gizlilik metni: tiklamadan Google'a baglanti yok). */
(function(){
  document.querySelectorAll(".harita-yukle[data-harita]").forEach(function(b){
    b.addEventListener("click", function(){
      var f = document.createElement("iframe");
      f.src = b.dataset.harita;
      f.title = "3dartolyemiz atölyesinin Google Haritalar'daki konumu";
      f.setAttribute("referrerpolicy", "strict-origin-when-cross-origin");
      f.setAttribute("allowfullscreen", "");
      b.replaceWith(f);
    });
  });
})();
