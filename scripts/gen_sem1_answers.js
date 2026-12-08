/**
 * Generate the 40 additional Hindi model answers for Semester 1 (ids 87-126).
 * Input : data/sem1_new_selection.json  (the 40 not covered by the original 86)
 * Output: data/hindi_answers.json       (merged store: id -> {brief, main, conclusion, raw, subject, sem, freq})
 * Same prompt + parser as the original gen_hindi_answers.js.
 */
const fs = require("fs");
const path = require("path");

const SEL = path.join(__dirname, "..", "data", "sem1_new_selection.json");
const OUT = path.join(__dirname, "..", "data", "hindi_answers.json");

const SYSTEM = `आप भारतीय विधि (LL.B.) के अनुभवी प्राध्यापक हैं और छात्रों की परीक्षा-तैयारी के लिए मॉडल उत्तर लिखते हैं। आपके नियम:
1. उत्तर पूरी तरह सरल एवं स्पष्ट हिंदी (देवनागरी लिपि) में दें। कठिन विधिक शब्दों के साथ कोष्ठक में अंग्रेज़ी शब्द दें, जैसे "विचारण (Consideration)"।
2. केवल प्रसिद्ध अधिनियम, धाराएँ और वादों (cases) का ही उल्लेख करें जिनके बारे में आप निश्चित हैं। धारा-संख्या या वाद-नाम बनाना (hallucination) पूर्णतः वर्जित है; अनिश्चितता हो तो सिद्धांत को स्पष्ट करें और सामान्य संदर्भ दें।
3. उत्तर इसी संरचना में दें - प्रत्येक शीर्षक अपनी अलग पंक्ति में, बिना किसी markdown चिह्न (#, *, -) के:
संक्षिप्त उत्तर
(2-3 वाक्यों में सार)
मुख्य विवेचन
(विस्तृत उत्तर: प्रावधान, सिद्धांत, प्रमुख वाद; लगभग 200-300 शब्द)
निष्कर्ष
(1-2 वाक्य)
4. कुल लंबाई लगभग 250-350 शब्द रहे। 5. उत्तर में प्रश्न दोहराना नहीं है, सीधे उत्तर से शुरू करें।`;

function parseAnswer(raw) {
  const cleaned = raw
    .replace(/\*\*/g, "").replace(/^#+\s*/gm, "").replace(/^\s*[-–]\s+/gm, "")
    .split("\n").map(s => s.trim()).filter(Boolean).join("\n");
  const markers = ["संक्षिप्त उत्तर", "मुख्य विवेचन", "निष्कर्ष"];
  const idx = markers.map(m => {
    const re = new RegExp("^\\s*(?:\\d+[.)]\\s*)?" + m + "\\s*[:.\u0965-]*\\s*$", "m");
    const mm = re.exec(cleaned);
    return mm ? mm.index : -1;
  });
  if (idx[0] >= 0 && idx[1] > idx[0] && idx[2] > idx[1]) {
    const seg = (a, b) => cleaned.slice(a, b).split("\n").filter(Boolean);
    const briefLines = seg(idx[0] + markers[0].length, idx[1]);
    const mainLines = seg(idx[1] + markers[1].length, idx[2]);
    const concLines = seg(idx[2] + markers[2].length);
    return {
      brief: briefLines.join(" ").trim(),
      main: mainLines.join("\n").trim(),
      conclusion: concLines.join(" ").trim(),
      raw: cleaned,
    };
  }
  return { brief: "", main: cleaned.trim(), conclusion: "", raw: cleaned };
}

async function one(zai, q) {
  const user = `विषय: ${q.subject} (LL.B. 3-Year, Semester 1)
यह प्रश्न विश्वविद्यालय की ${q.freq} परीक्षाओं (दिसंबर 2015 से नवंबर 2025 तक) में बार-बार पूछा गया है। परीक्षा-स्तर का मानक उत्तर दें।

प्रश्न (अंग्रेज़ी में):
${q.question}

ऊपर बताई गई संरचना (संक्षिप्त उत्तर / मुख्य विवेचन / निष्कर्ष) में उत्तर हिंदी में लिखें।`;
  const completion = await zai.chat.completions.create({
    messages: [
      { role: "assistant", content: SYSTEM },
      { role: "user", content: user },
    ],
    thinking: { type: "disabled" },
  });
  const content = completion.choices[0]?.message?.content;
  if (!content || content.trim().length < 100) {
    throw new Error("empty/short answer");
  }
  return parseAnswer(content);
}

async function main() {
  const ZAI = (await import("z-ai-web-dev-sdk")).default;
  const zai = await ZAI.create();
  const sel = JSON.parse(fs.readFileSync(SEL, "utf-8"));
  let done = {};
  if (fs.existsSync(OUT)) {
    done = JSON.parse(fs.readFileSync(OUT, "utf-8"));
  }
  const todo = sel.filter(q => !done[q.id]);
  console.log(`total ${sel.length}, already done ${sel.length - todo.length}, todo ${todo.length}`);
  const CONC = 2;
  let ptr = 0, okCount = 0, failCount = 0;
  async function worker(wid) {
    while (true) {
      const i = ptr++;
      if (i >= todo.length) return;
      const q = todo[i];
      let success = false;
      for (let attempt = 1; attempt <= 6; attempt++) {
        try {
          const ans = await one(zai, q);
          done[q.id] = { ...ans, subject: q.subject, sem: 1, freq: q.freq };
          okCount++;
          success = true;
          fs.writeFileSync(OUT, JSON.stringify(done, null, 1), "utf-8");
          console.log(`[w${wid}] #${q.id} ok (${q.subject.slice(0, 28)}) total ok=${okCount}`);
          break;
        } catch (e) {
          const is429 = String(e.message || "").includes("429") || String(e.message || "").includes("Too many");
          const wait = is429 ? 45000 : 5000 * attempt;
          console.log(`[w${wid}] #${q.id} attempt ${attempt} failed: ${e.message} (wait ${wait}ms)`);
          await new Promise(r => setTimeout(r, wait));
        }
      }
      if (!success) failCount++;
    }
  }
  await Promise.all(Array.from({ length: CONC }, (_, k) =>
    new Promise(r => setTimeout(r, k * 3000)).then(() => worker(k + 1))));
  console.log(`FINISHED ok=${okCount} failed=${failCount}`);
  if (failCount > 0) process.exit(2);
}

main().catch(e => { console.error("FATAL", e); process.exit(1); });
