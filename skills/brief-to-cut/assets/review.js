"use strict";
const shots = Array.from(document.querySelectorAll("article"));
const video = document.querySelector("video");
const image = document.querySelector("figure img");
const legend = document.querySelector(".legend");
let current;

function select(shot) {
  if (shot === current) return;
  if (current) current.querySelector("button").removeAttribute("aria-current");
  current = shot;
  shot.querySelector("button").setAttribute("aria-current", "true");
  if (image) {
    image.src = shot.dataset.image;
    image.alt = shot.querySelector("small").textContent;
  }
  if (legend) legend.textContent = shot.querySelector("span").textContent;
}
for (const shot of shots) {
  const button = shot.querySelector("button");
  button.disabled = false;
  button.addEventListener("click", () => {
    select(shot);
    if (video) {
      video.currentTime = Number(shot.dataset.start);
      video.play().catch(() => { /* Keep native controls available if playback is blocked. */ });
    }
    const preview = document.querySelector("figure");
    if (preview.getBoundingClientRect().bottom < 60) preview.scrollIntoView({ block: "start" });
  });
}
select(shots[0]);
if (video) {
  video.addEventListener("timeupdate", () => {
    let active = shots[0];
    for (const shot of shots) {
      if (Number(shot.dataset.start) > video.currentTime) break;
      active = shot;
    }
    select(active);
  });
}
