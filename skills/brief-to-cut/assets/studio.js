"use strict";
const el = id => document.getElementById(id);
const value = id => el(id).value;
const show = (id, on) => { el(id).parentElement.hidden = !on; };
const pretty = s => s.replaceAll("_", " ").replace(/\b[a-z]/g, c => c.toUpperCase());
const accents = {
  en: ["american", "british", "australian", "irish", "canadian", "indian"],
  es: ["spanish", "mexican", "argentinian"], pt: ["brazilian"], fr: ["french", "canadian"],
  de: ["german", "austrian"], sv: ["swedish"], ar: ["egyptian", "levantine", "gulf"], fa: ["persian"]
};
const speech = new Audio();
const music = new Audio(DATA.music);
music.loop = true;
const bars = Array.from({length: 52}, (_, i) => {
  const b = document.createElement("i");
  b.style.height = (12 + 80 * Math.abs(Math.sin(i * 3.8) * Math.cos(i * 0.21))) + "%";
  el("bars").append(b);
  return b;
});
function options(id, list, selected, title = pretty) {
  const field = el(id);
  field.replaceChildren(...list.map(x => new Option(x ? title(x) : "Any", x)));
  if (list.includes(selected)) field.value = selected;
}
function stop() {
  speech.pause();
  music.pause();
  speech.currentTime = 0;
  music.currentTime = 0;
  paint();
}
function paint() {
  const paused = speech.paused || speech.ended;
  el("icon").setAttribute("d", paused ? "M9 5L27 16 9 27Z" : "M8 6h6v20H8zM18 6h6v20h-6z");
  el("play").setAttribute("aria-label", paused ? "Play voice sample" : "Pause voice sample");
  el("clock").textContent = "0:" + String(Math.floor(speech.currentTime)).padStart(2, "0");
  const fraction = speech.currentTime / speech.duration || 0;
  bars.forEach((b, i) => b.classList.toggle("lit", i < fraction * bars.length));
}
function musicLevel() {
  speech.playbackRate = Number(value("speed"));
  music.volume = value("music") === "glow" ? Math.pow(10, Number(value("level")) / 20) * .5 : 0;
  el("rate").value = speech.playbackRate.toFixed(2) + "×";
  el("db").value = value("level") + " dB";
  show("level", value("music") !== "off");
}
function save() {
  musicLevel();
  const cfg = {engine: value("engine"), language: value("language"), speed: Number(value("speed")),
               music: value("music"), music_db: Number(value("level"))};
  for (const id of ["accent", "speaker", "gender", "age", "style", "emotion"]) {
    if (!el(id).parentElement.hidden && value(id)) cfg[id] = value(id);
  }
  el("save").href = "data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify(cfg, null, 2));
  const paid = ["openai", "elevenlabs"].includes(cfg.engine);
  const flags = " --profile voice.json" + (paid ? " --voice " + cfg.engine : "");
  const setup = cfg.engine === "openai" ? 'python3 -m pip install "websockets>=14.2,<17"\n\n' : "";
  el("commands").textContent = setup + "python3 agent.py preview" + flags + " --out runs/listen\n\n" +
    "python3 agent.py demo" + flags + " --render --out runs/video";
}
function update(event) {
  const id = event?.target.id;
  if (["level","music","speed"].includes(id)) return save();
  stop();
  const lang = value("language");
  const samples = Object.values(DATA.samples).filter(v => v.language === lang);
  const available = samples.length > 0;
  el("engine").querySelector('[value="kokoro"]').disabled = !available;
  if (!available && value("engine") === "kokoro") el("engine").value = "espeak";
  const engine = value("engine");
  const neural = engine === "kokoro";
  const ai = engine === "openai";
  const eleven = engine === "elevenlabs";
  const localAccent = engine === "espeak" ? Object.keys(DATA.espeak[lang]) : accents[lang];
  const choices = neural ? [...new Set(samples.map(v => v.accent))] : ["", ...localAccent];
  options("accent", choices, value("accent"));
  const group = samples.filter(v => v.accent === value("accent"));
  options("gender", neural ? [...new Set(group.map(v => v.gender))] : ["","female","male"], value("gender"));
  const pool = group.filter(v => v.gender === value("gender"));
  const names = neural ? pool.map(v => v.speaker) : ["", ...DATA.speakers];
  options("speaker", names, value("speaker"), name => pretty(neural ? name.split("_")[1] : name));
  if (ai) el("speaker").options[0].text = "Automatic";
  show("gender", engine !== "say");
  show("speaker", neural || ai);
  show("age", ai || eleven);
  show("style", ai);
  show("emotion", ai);
  const clip = neural ? DATA.samples[value("speaker")] : null;
  if (clip) speech.src = clip.audio;
  el("playback").hidden = !clip;
  el("line").textContent = DATA.languages[lang].line;
  el("line").lang = lang;
  el("name").textContent = clip ? pretty(clip.speaker.split("_")[1]) + " · " + pretty(clip.accent)
    : el("engine").selectedOptions[0].text.split(" · ")[0];
  el("badge").textContent = clip ? "Kokoro / AI voice sample" : "Preview via command line";
  el("status").textContent = clip ? "Recorded AI sample. The browser approximates speed and mix. Render a preview for the exact result."
    : (ai || eleven ? "The preview command uses a paid API. Keep keys in your environment." :
       "Run the command below to listen with the selected local engine.");
  el("hint").textContent = {
    kokoro: "Sample voices are bundled. Generating new lines requires the local Kokoro model.",
    espeak: "A lightweight local voice for timing drafts. Requires eSpeak NG.",
    say: "macOS uses installed voices. Choose Any if a regional voice is unavailable.",
    openai: "GPT-Realtime-2.1 mini · Try Marin or Cedar. Compare the recording with your script. Accent, age and emotion can vary.",
    elevenlabs: "Filters select a matching voice from your account. Leave all filters on Any to use ELEVENLABS_VOICE_ID."
  }[engine];
  save();
}
function reset() {
  options("language", Object.keys(DATA.languages), "en", k => DATA.languages[k].name);
  options("style", DATA.styles, "natural");
  options("emotion", DATA.emotions, "neutral");
  options("age", ["","young","middle_aged","old"], "");
  el("engine").querySelector('[value="kokoro"]').disabled = false;
  el("engine").value = "kokoro";
  el("speed").value = ".90";
  el("music").value = "glow";
  el("level").value = "-17";
  for (const id of ["accent","speaker","gender"]) el(id).replaceChildren();
  update();
}
el("settings").addEventListener("input", update);
el("reset").addEventListener("click", reset);
el("play").addEventListener("click", async () => {
  if (!speech.paused) { speech.pause(); music.pause(); return; }
  try {
    musicLevel();
    await Promise.all([speech.play(), music.play()]);
  } catch {
    stop();
    el("status").textContent = "Playback unavailable. Open the downloaded HTML in a current browser.";
  }
});
speech.addEventListener("ended", stop);
for (const name of ["timeupdate","play","pause"]) speech.addEventListener(name, paint);
reset();
