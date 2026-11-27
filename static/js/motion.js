/**
 * Winter Arc — Single-Frame 3D Scrollytelling + Motion.dev Engine
 * Keeps every chapter 100% legible in one pinned viewport frame with smooth 3D transitions
 * when scrolling up or down, plus 3D card tilt and scroll-reactive snow/embers.
 */
(function() {
  'use strict';

  var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canHover = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  var M = window.Motion || null;

  // 1. Top Scroll Progress Bar
  var progressBar = document.createElement('div');
  progressBar.id = 'wa-scroll-progress';
  progressBar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(progressBar);

  var navbar = document.getElementById('global-navbar');
  var scrollyTrack = document.getElementById('wa-scrolly-track');
  var scenes = scrollyTrack ? Array.prototype.slice.call(scrollyTrack.querySelectorAll('.wa-scene')) : [];
  var dots = Array.prototype.slice.call(document.querySelectorAll('#wa-scene-dots .wa-dot'));
  var scrollVelocity = 0;
  var lastScrollY = window.scrollY || 0;

  function layoutScrollyTrack() {
    if (!scrollyTrack || !scenes.length || prefersReduced) return;
    scrollyTrack.style.height = (scenes.length * 100) + 'vh';
  }
  layoutScrollyTrack();
  window.addEventListener('resize', layoutScrollyTrack, { passive: true });

  function scrollToScene(index) {
    if (!scrollyTrack || !scenes.length) return;
    var clamped = Math.max(0, Math.min(scenes.length - 1, index));
    var trackTop = scrollyTrack.offsetTop;
    var step = Math.max((scrollyTrack.offsetHeight - window.innerHeight) / Math.max(scenes.length - 1, 1), 1);
    window.scrollTo({ top: trackTop + clamped * step, behavior: 'smooth' });
  }

  dots.forEach(function(dot) {
    dot.addEventListener('click', function() {
      scrollToScene(parseInt(dot.getAttribute('data-goto'), 10) || 0);
    });
  });

  if (scrollyTrack && scenes.length && !prefersReduced) {
    document.querySelectorAll('a[href^="/#"], a[href^="#"]').forEach(function(link) {
      link.addEventListener('click', function(e) {
        var href = link.getAttribute('href') || '';
        var hash = href.indexOf('#') !== -1 ? href.slice(href.indexOf('#') + 1) : '';
        if (!hash) return;
        for (var i = 0; i < scenes.length; i++) {
          if (scenes[i].getAttribute('data-anchor') === hash) {
            e.preventDefault();
            scrollToScene(i);
            return;
          }
        }
      });
    });
  }

  // Lerped Smooth-Inertia 3D Scrollytelling:
  // Smoothly interpolates scroll progress so chapter transitions glide effortlessly up & down.
  var targetRaw = 0;
  var currentRaw = 0;
  var lerpRunning = false;

  function renderScrolly(raw) {
    if (!scrollyTrack || !scenes.length || prefersReduced) return;
    var activeIdx = Math.round(Math.max(0, Math.min(scenes.length - 1, raw)));

    for (var i = 0; i < scenes.length; i++) {
      var s = scenes[i];
      var d = raw - i;
      var absD = Math.abs(d);

      if (absD <= 0.16) {
        s.style.opacity = '1';
        s.style.transform = 'translate3d(0, 0, 0) scale(1) rotateX(0deg)';
        s.classList.add('is-active');
        continue;
      }

      if (absD >= 0.82) {
        s.style.opacity = '0';
        s.style.transform = d < 0
          ? 'translate3d(0, 48px, -160px) scale(0.90) rotateX(8deg)'
          : 'translate3d(0, -48px, 100px) scale(1.08) rotateX(-6deg)';
        s.classList.remove('is-active');
        continue;
      }

      var t = (absD - 0.16) / 0.66;
      var eased = t * t * (3 - 2 * t);
      var opacity = 1 - eased;
      var scale = d < 0 ? (1 - eased * 0.10) : (1 + eased * 0.08);
      var ty = (d < 0 ? eased * 48 : -eased * 48).toFixed(1);
      var tz = (d < 0 ? -eased * 160 : eased * 100).toFixed(1);
      var rx = (d < 0 ? eased * 8 : -eased * 6).toFixed(2);

      s.style.opacity = opacity.toFixed(3);
      s.style.transform =
        'translate3d(0, ' + ty + 'px, ' + tz + 'px) ' +
        'scale(' + scale.toFixed(3) + ') ' +
        'rotateX(' + rx + 'deg)';

      if (i === activeIdx) s.classList.add('is-active');
      else s.classList.remove('is-active');
    }

    for (var k = 0; k < dots.length; k++) {
      if (k === activeIdx) dots[k].classList.add('is-active');
      else dots[k].classList.remove('is-active');
    }
  }

  function stepLerp() {
    var diff = targetRaw - currentRaw;
    if (Math.abs(diff) < 0.001) {
      currentRaw = targetRaw;
      renderScrolly(currentRaw);
      lerpRunning = false;
      return;
    }
    currentRaw += diff * 0.16;
    renderScrolly(currentRaw);
    requestAnimationFrame(stepLerp);
  }

  function updateScrollyScenes(scrollTop) {
    if (!scrollyTrack || !scenes.length || prefersReduced) return;
    var trackTop = scrollyTrack.offsetTop;
    var maxTravel = Math.max(scrollyTrack.offsetHeight - window.innerHeight, 1);
    targetRaw = Math.max(0, Math.min(scenes.length - 1, ((scrollTop - trackTop) / maxTravel) * (scenes.length - 1)));
    if (!lerpRunning) {
      lerpRunning = true;
      requestAnimationFrame(stepLerp);
    }
  }

  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function() {
      var scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
      scrollVelocity = Math.max(-40, Math.min(40, scrollTop - lastScrollY));
      lastScrollY = scrollTop;

      var docHeight = Math.max(document.documentElement.scrollHeight - window.innerHeight, 1);
      var ratio = Math.min(Math.max(scrollTop / docHeight, 0), 1);
      progressBar.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';

      updateScrollyScenes(scrollTop);

      if (navbar) {
        if (scrollTop > 24 || (scrollyTrack && scrollTop > 10)) {
          navbar.classList.add('wa-navbar-scrolled');
        } else {
          navbar.classList.remove('wa-navbar-scrolled');
        }
      }
      ticking = false;
    });
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // Motion.inView for post-login app cards (outside scrollyTrack)
  if (M && M.inView && M.animate && !prefersReduced && !scrollyTrack) {
    var appCards = document.querySelectorAll('.app-shell-canvas article, .app-shell-canvas .wa-card, .app-shell-canvas .wa-card-primary');
    appCards.forEach(function(el) {
      if (el.classList.contains('dash-reveal')) return;
      M.inView(el, function() {
        M.animate(el, { opacity: [0.4, 1], y: [20, 0] }, { duration: 0.55, ease: [0.16, 1, 0.3, 1] });
      }, { amount: 0.15 });
    });
  }

  // 3D Perspective Tilt + Specular Light Sheen on [data-tilt] cards
  if (!prefersReduced && canHover) {
    var tiltCards = document.querySelectorAll('[data-tilt]');
    tiltCards.forEach(function(card) {
      var maxTilt = Math.max(parseFloat(card.getAttribute('data-tilt')) || 5, 5);
      card.classList.add('wa-tilt-card');

      card.addEventListener('mousemove', function(e) {
        var r = card.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width;
        var py = (e.clientY - r.top) / r.height;
        var rx = (-(py - 0.5) * maxTilt * 2).toFixed(2);
        var ry = ((px - 0.5) * maxTilt * 2).toFixed(2);
        card.style.setProperty('--sheen-x', (px * 100).toFixed(1) + '%');
        card.style.setProperty('--sheen-y', (py * 100).toFixed(1) + '%');
        card.style.transform = 'perspective(1000px) rotateX(' + rx + 'deg) rotateY(' + ry + 'deg) translateZ(10px) scale(1.01)';
      });

      card.addEventListener('mouseleave', function() {
        card.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg) translateZ(0px) scale(1)';
      });
    });
  }

  // 3D Scroll-Reactive Winter Snow & Ember Canvas on Landing Page
  var atmoCanvas = document.getElementById('landing-atmosphere');
  if (atmoCanvas && !prefersReduced) {
    var ctx = atmoCanvas.getContext('2d');
    if (ctx) {
      var w = 0, h = 0;
      var particles = [];
      var count = window.innerWidth < 768 ? 40 : 85;

      function resize() {
        w = atmoCanvas.width = window.innerWidth;
        h = atmoCanvas.height = window.innerHeight;
      }
      resize();
      window.addEventListener('resize', resize, { passive: true });

      for (var i = 0; i < count; i++) {
        var isEmber = i % 5 === 0;
        var depth = 0.25 + Math.random() * 0.9;
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: (isEmber ? 1.8 : 1.2) + depth * 2.0,
          vx: (Math.random() - 0.5) * 0.4 * depth,
          vy: isEmber ? -(0.3 + Math.random() * 0.55) * depth : (0.3 + Math.random() * 0.65) * depth,
          alpha: (isEmber ? 0.7 : 0.45) * Math.min(depth, 1),
          depth: depth,
          ember: isEmber
        });
      }

      function draw() {
        ctx.clearRect(0, 0, w, h);
        scrollVelocity *= 0.9;
        for (var i = 0; i < particles.length; i++) {
          var p = particles[i];
          p.x += p.vx;
          p.y += p.vy - scrollVelocity * 0.3 * p.depth;
          if (p.y > h + 12) { p.y = -12; p.x = Math.random() * w; }
          if (p.y < -12) { p.y = h + 12; p.x = Math.random() * w; }
          if (p.x > w + 12) p.x = -12;
          if (p.x < -12) p.x = w + 12;

          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fillStyle = p.ember
            ? 'rgba(255, 90, 79, ' + p.alpha.toFixed(2) + ')'
            : 'rgba(244, 241, 236, ' + p.alpha.toFixed(2) + ')';
          ctx.fill();
        }
        requestAnimationFrame(draw);
      }
      requestAnimationFrame(draw);
    }
  }

  // Universal Back-to-Previous-Page behavior on sub-page top navigation links
  (function initBackLinks() {
    var ref = document.referrer;
    if (!ref || window.history.length <= 1) return;
    var sameOrigin = false;
    try {
      sameOrigin = new URL(ref).origin === window.location.origin && ref !== window.location.href;
    } catch (e) {
      sameOrigin = false;
    }
    if (!sameOrigin) return;

    var backLinks = document.querySelectorAll('.wa-back-link');
    backLinks.forEach(function(link) {
      var text = (link.textContent || '').trim();
      if (text.endsWith('→') || link.getAttribute('aria-label') === 'Back to Dashboard') {
        return;
      }
      var labelSpan = link.querySelector('span:not([aria-hidden="true"])');
      if (labelSpan) {
        labelSpan.textContent = 'Back';
      }
      link.setAttribute('aria-label', 'Back to previous page');
      link.addEventListener('click', function(e) {
        e.preventDefault();
        window.history.back();
      });
    });
  })();
})();
