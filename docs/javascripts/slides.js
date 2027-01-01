// Buttons for the feature slideshow on the start page.
function startSlides() {
  const track = document.querySelector(".bh-slides");
  if (!track || track.dataset.ready) return;
  track.dataset.ready = "true";
  const slides = [...track.children];
  const video = track.querySelector("video");
  let current = -1;
  let playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (video && !playing) video.controls = true;
  else video?.addEventListener("click", () => {
    playing = video.paused;
    if (playing) video.play();
    else video.pause();
  });

  const button = (content, label, onClick) => {
    const b = document.createElement("button");
    b.type = "button";
    b.innerHTML = content;
    if (label) b.setAttribute("aria-label", label);
    b.addEventListener("click", onClick);
    return b;
  };
  const arrow = (points) => `<svg viewBox="0 0 24 24" aria-hidden="true"><polyline points="${points}"/></svg>`;
  const go = (i) => track.scrollTo({ left: ((i + slides.length) % slides.length) * track.clientWidth });

  const nav = document.createElement("div");
  nav.className = "bh-nav";
  const tabs = document.createElement("div");
  tabs.className = "bh-tabs";
  tabs.append(...slides.map((s, i) => button(s.dataset.label, "", () => go(i))));
  const back = button(arrow("15 5 8 12 15 19"), "Previous", () => go(current - 1));
  const next = button(arrow("9 5 16 12 9 19"), "Next", () => go(current + 1));
  nav.append(back, tabs, next);
  track.before(nav);

  const showTab = () => {
    const tab = tabs.children[current];
    tabs.scrollTo({ left: tab.offsetLeft - (tabs.clientWidth - tab.offsetWidth) / 2 });
  };
  const update = () => {
    const i = Math.round(track.scrollLeft / track.clientWidth);
    if (i === current || !slides[i]) return;
    current = i;
    [...tabs.children].forEach((t, k) => t.setAttribute("aria-current", String(k === i)));
    showTab();
    // load the neighbours early so they are there when you get to them
    for (const s of slides.slice(Math.max(0, i - 1), i + 2)) s.querySelectorAll("img").forEach((img) => (img.loading = "eager"));
    if (video && playing && slides[i].contains(video)) video.play().catch(() => {});
    else video?.pause();
  };
  track.addEventListener("scroll", update, { passive: true });
  // keep the same slide in view when the window changes size
  addEventListener("resize", () => track.scrollTo({ left: current * track.clientWidth, behavior: "instant" }));
  // open the right slide for links to a heading inside it, such as search results
  const openLinked = () => {
    const i = slides.findIndex((s) => location.hash && s.querySelector("#" + CSS.escape(decodeURIComponent(location.hash.slice(1)))));
    if (i >= 0) track.scrollTo({ left: i * track.clientWidth, behavior: "instant" });
  };
  addEventListener("hashchange", openLinked);
  addEventListener("load", openLinked);
  openLinked();
  update();
  document.fonts.ready.then(showTab); // the web font changes the width of the buttons
}

if (typeof document$ !== "undefined") document$.subscribe(startSlides);
else startSlides();
