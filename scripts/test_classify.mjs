// Tests classify() in web/command/command.js on the demo script (docs/demo-script.md), line by line as it arrives.
//   node scripts/test_classify.mjs
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";

const src = readFileSync(fileURLToPath(new URL("../web/command/command.js", import.meta.url)), "utf8");
const section = src.slice(src.indexOf("/* ---------------- what the caller said"), src.indexOf("/* ---------------- ingest"));
const classify = new Function("now", `${section}\nreturn classify;`)(() => Date.now());

let failures = 0;
const check = (name, ok, detail) => {
  if (!ok) failures++;
  console.log(`${ok ? "  ok  " : "  FAIL"} ${name}${ok ? "" : `  -> ${detail}`}`);
};
const run = (transcript) => classify({source: "live", focus: true, transcript});
const A = (text) => ({role: "agent", text});
const C = (text) => ({role: "caller", text});

// Prints the labels after every caller line, then returns the final classification.
function replay(title, transcript) {
  console.log(`\n${title}`);
  let k;
  transcript.forEach((line, i) => {
    if (line.role !== "caller") return;
    k = run(transcript.slice(0, i + 1));
    console.log(`  "${line.text}"\n      -> [${k.chips.map((c) => c.label).join(" | ")}]  severity=${k.severity} injury=${k.injury}`);
  });
  return k;
}

const callerOne = [
  A("Bangkok emergency line, what is your emergency?"),
  C("The road at Asok junction is flooded. The water is knee-high and cars are stalling."),
  A("Where exactly is this? A road, soi, junction or BTS station is fine."),
  C("Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS."),
  A("Is anyone hurt, trapped or in danger?"),
  C("No, nobody's hurt."),
  A("Police (191) is being alerted. Please stay on the line. Can I have your name and a number to call you back on?"),
  C("Somsri. 081 ••• 5678."),
  A("So that's Asok junction, where Sukhumvit Road crosses Asok Montri. Is that correct?"),
  C("Yes, that's right."),
];
const callerTwo = [
  A("Bangkok emergency line, what is your emergency?"),
  C("The water is rising really fast at Asok junction, and an elderly woman is stuck in her car."),
  A("Are you calling about the flood at Asok junction that was already reported?"),
  C("Yes, that's the one."),
  A("Is anyone hurt, trapped or in danger?"),
  C("She can't get out of the car. I don't know if she's hurt."),
  A("Help is already being arranged for this incident, and your details were passed on. Can I have your name and a number to call you back on?"),
  C("Malee. 089 ••• 5432."),
  A("So that's Asok junction, Sukhumvit Road. Is that correct?"),
  C("Yes."),
];

const k1 = replay("Caller one (Somsri)", callerOne);
const first = run(callerOne.slice(0, 2));
check("caller one, first line: flood report", first.kind === "Flood report", first.kind);
check("caller one, first line: witness on the street", first.witness && first.chips.some((c) => c.label === "Witness on the street"), JSON.stringify(first.chips));
check("caller one, first line: knee-high", first.level === "Knee-high", first.level);
check("caller one, first line: cars stalling", first.stalling, first.hazards);
check("caller one, first line: injuries not stated yet (no chip)", first.injury === null, first.injury);
check("caller one: kind is flood report", k1.kind === "Flood report", k1.kind);
check("caller one: NOT injured", !k1.injured && k1.notHurt && k1.injury === "none", k1.injury);
check("caller one: not trapped", !k1.trapped, k1.trapped);
check("caller one: not rising (never said)", !k1.rising, k1.rising);
check("caller one: severity high (knee-high, cars stalling)", k1.severity === "high", k1.severity);
check("caller one: labels", JSON.stringify(k1.chips.map((c) => c.label)) === JSON.stringify(["Flood report", "Witness on the street", "Knee-high, cars stalling", "Nobody hurt"]), k1.chips.map((c) => c.label));
check("caller one: read-back 'Yes, that's right' is not a same-incident confirmation", !k1.sameIncident, k1.sameIncident);

const k2 = replay("Caller two (Malee)", callerTwo);
const second = run(callerTwo.slice(0, 2));
check("caller two, first line: person trapped", second.trapped && second.kind === "Person trapped", second.kind);
check("caller two, first line: in a car, not a building", second.inCar && !second.inside, `${second.inCar}/${second.inside}`);
check("caller two, first line: elderly woman", second.elderly && second.who === "Elderly woman", second.who);
check("caller two, first line: rising fast", second.rising && second.fast, `${second.rising}/${second.fast}`);
check("caller two, first line: injuries unknown chip", second.chips.some((c) => c.label === "Injuries unknown"), second.chips.map((c) => c.label));
check("caller two: same incident after 'Yes, that's the one'", run(callerTwo.slice(0, 4)).sameIncident, false);
check("caller two: caller is not the one trapped (third party)", !k2.selfTrapped, k2.selfTrapped);
check("caller two: injuries UNKNOWN, not injured", k2.injury === "unknown" && !k2.injured && !k2.notHurt, k2.injury);
check("caller two: severity critical", k2.severity === "critical", k2.severity);
check("caller two: labels", JSON.stringify(k2.chips.map((c) => c.label)) === JSON.stringify(["Person trapped", "Elderly woman in a car", "Water rising fast", "Injuries unknown"]), k2.chips.map((c) => c.label));
check("caller two: at most 4 labels", k2.chips.length <= 4, k2.chips.length);

const house = replay("Earlier house scenario (Soi 23)", [
  A("FloodLink emergency line. What is happening, and where are you?"),
  C("Please help me. I'm trapped inside my house on Sukhumvit Soi 23, near Asok."),
  A("Are you hurt, and is anyone with you?"),
  C("I'm not hurt. I'm with my mother, she can't walk. The water is coming in the door."),
  A("How deep is the water inside?"),
  C("Up to my knees, and it's still rising. We can't get out."),
]);
check("house: trapped, caller is inside", house.trapped && house.selfTrapped && house.inside && !house.outside, JSON.stringify(house.chips));
check("house: cannot walk, knee-high rising, not hurt", house.cannotWalk && house.level === "Knee-high" && house.rising && house.notHurt, JSON.stringify(house));
const street = replay("Earlier street scenario (Soi 23 witness)", [
  C("I'm outside on the street in Sukhumvit Soi 23, near Asok. The whole soi is flooded."),
  A("How deep is the water?"),
  C("Above my knees, and it's rising fast. Cars can't pass."),
  A("Is this the flooding already reported on Sukhumvit Soi 23?"),
  C("Yes. There's a house where people are shouting from the window."),
]);
check("street: witness, above the knee, rising fast, impassable, shouting, same incident",
  street.witness && street.level === "Above the knee" && street.fast && street.hazards.includes("Road impassable to cars") && street.shouting && street.sameIncident && !street.trapped,
  JSON.stringify(street.chips));

console.log("\nVariants");
const one = (text, asked) => run(asked ? [A(asked), C(text)] : [C(text)]);
const cases = [
  ["No one is hurt.", (k) => k.injury === "none"],
  ["Nobody is injured, thank god.", (k) => k.injury === "none"],
  ["I'm not hurt but my husband is bleeding.", (k) => k.injury === "injured"],
  ["I'm not sure if anyone is hurt.", (k) => k.injury === "unknown"],
  ["He might be hurt, he's not answering.", (k) => k.injury === "unknown"],
  ["She is hurt, her leg is broken.", (k) => k.injury === "injured"],
  ["No.", (k) => k.injury === "none", "Is anyone hurt, trapped or in danger?"],
  ["No.", (k) => k.injury === null, "Where exactly is this?"],
  ["Cars are stuck in the water at the junction.", (k) => !k.trapped && k.stalling],
  ["My car is stuck and I can't get out.", (k) => k.trapped && k.selfTrapped && k.inCar],
  ["I'm stuck in my car on Sukhumvit Road.", (k) => k.trapped && k.selfTrapped && k.inCar && !k.inside],
  ["We are trapped inside, the water is up to our waist.", (k) => k.trapped && k.inside && k.level === "Waist-high" && k.kind === "People trapped"],
  ["Nobody is trapped, people can still walk out.", (k) => !k.trapped],
  ["My grandmother can't get out of the house.", (k) => k.trapped && !k.selfTrapped && k.inside && k.who === "Elderly woman"],
  ["The water is not rising any more, it's ankle deep.", (k) => !k.rising && k.level === "Ankle-deep"],
  ["It's coming up quickly, past my knees.", (k) => k.rising && k.fast && k.level === "Knee-high"],
  ["An old man is stranded on the roof of his car.", (k) => k.trapped && k.who === "Elderly man"],
  ["There is a live wire in the water near the soi.", (k) => k.hazards.includes("Electrical hazard") && !k.trapped],
  ["My bus is stuck, the driver says wait.", (k) => !k.trapped && k.stalling],
];
for (const [text, ok, asked] of cases) {
  const k = one(text, asked);
  check(`${asked ? `[after "${asked}"] ` : ""}"${text}" -> [${k.chips.map((c) => c.label).join(" | ")}] injury=${k.injury}`, ok(k), JSON.stringify({trapped: k.trapped, self: k.selfTrapped, inCar: k.inCar, inside: k.inside, injury: k.injury, level: k.level, rising: k.rising, who: k.who}));
}
const notSame = run([A("Are you calling about the flood at Asok junction that was already reported?"), C("No, this is somewhere else.")]);
check("'No, this is somewhere else' is a different incident", notSame.differentIncident && !notSame.sameIncident, JSON.stringify(notSame));

console.log(failures ? `\n${failures} failed` : "\nall passed");
process.exit(failures ? 1 : 0);
