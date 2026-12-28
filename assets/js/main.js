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

/* Urun sayfasi: secilen boy, adet, boya ve tarih WhatsApp taslagina eklenir. Veri siteye gitmez. */
(function(){
  var f = document.querySelector("form.teklif");
  if(!f) return;
  var a = f.parentNode.querySelector('a[href^="https://wa.me/"]');
  if(!a) return;
  f.hidden = false;
  f.addEventListener("submit", function(e){ e.preventDefault(); });
  var ilk = new URL(a.href);
  var mesaj = ilk.searchParams.get("text") || "";
  f.addEventListener("input", function(){
    var t = f.tarih.value ? f.tarih.value.split("-").reverse().join(".") : "";
    var ek = [["Boy", f.boy.value.trim()], ["Adet", f.adet.value], ["Boya", f.boya.value], ["Gereken tarih", t]]
      .filter(function(x){ return x[1]; }).map(function(x){ return x[0] + ": " + x[1]; }).join("\n");
    var bol = mesaj.lastIndexOf("\nhttps://");
    var yeni = ek ? (bol < 0 ? mesaj + "\n" + ek : mesaj.slice(0, bol) + "\n" + ek + mesaj.slice(bol)) : mesaj;
    a.href = ilk.origin + ilk.pathname + "?text=" + encodeURIComponent(yeni);
  });
})();

/* Katalog aramasi: dizin ilk harfte bir kez yuklenir. */
(function(){
  var q = document.getElementById("katalog-q");
  if(!q) return;
  var kutu = document.getElementById("katalog-sonuc"), say = document.getElementById("katalog-say");
  var veri = null;
  q.closest(".katalog-ara").hidden = false;
  function duz(s){ return s.toLocaleLowerCase("tr").replace(/[çğıöşüâ]/g, function(c){ return {"ç":"c","ğ":"g","ı":"i","ö":"o","ş":"s","ü":"u","â":"a"}[c]; }); }
  function ciz(){
    var k = duz(q.value.trim()).split(/\s+/).filter(Boolean);
    kutu.textContent = ""; say.textContent = "";
    if(!k.length || !veri) return;
    var bulunan = veri.filter(function(u){ return k.every(function(x){ return u.ara.indexOf(x) > -1; }); });
    say.textContent = bulunan.length ? bulunan.length + " çalışma bulundu" : "Katalogda yok. İstediğiniz ürünü WhatsApp'tan yazın, yapabiliyoruz.";
    bulunan.slice(0, 12).forEach(function(u){
      var d = document.createElement("div"), m = document.createElement("div"), i = document.createElement("img");
      var g = document.createElement("div"), h = document.createElement("h3"), a = document.createElement("a");
      d.className = "product-card"; m.className = "product-media"; g.className = "product-body";
      i.src = u.gorsel; i.alt = ""; i.width = 450; i.height = 600;
      a.href = "/urun/" + u.slug + "/"; a.textContent = u.ad;
      m.appendChild(i); h.appendChild(a); g.appendChild(h); d.appendChild(m); d.appendChild(g); kutu.appendChild(d);
    });
  }
  q.addEventListener("input", function(){
    if(veri){ ciz(); return; }
    fetch("/urun/arama.json").then(function(r){ return r.json(); }).then(function(d){
      veri = d.map(function(x){ return {ad:x[0], slug:x[1], gorsel:x[2], ara:duz(x.join(" "))}; }); ciz();
    }).catch(function(){ say.textContent = "Arama şu an açılamadı; aşağıdaki listeden bakabilirsiniz."; });
  });
})();
