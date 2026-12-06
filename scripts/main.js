const MODULE_ID = "gmj-memphis-dice";
const SYSTEM = { id: MODULE_ID, name: "GM Jeremy's Memphis Dice" };
const FACES = `modules/${MODULE_ID}/faces`;

/*
 * 80s Memphis-design dice. Each face is its own image (tools/build_faces.py):
 * colour corner blocks and squiggle-confetti patches are placed in 3D on the
 * Dice So Nice! meshes so they flow across edges; pink circles, teal triangles,
 * yellow zigzags and pink bars are drawn on individual faces.
 * The d4 uses text numbers over a matching pattern texture.
 */
const DICE = {
  d6:   ["1", "2", "3", "4", "5", "6"],
  d8:   ["1", "2", "3", "4", "5", "6", "7", "8"],
  d10:  ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
  d12:  ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
  d20:  Array.from({ length: 20 }, (_, i) => String(i + 1)),
  d100: ["10", "20", "30", "40", "50", "60", "70", "80", "90", "00"]
};

Hooks.once("diceSoNiceReady", async (dice3d) => {
  dice3d.addSystem(SYSTEM, "default");

  const base = {
    category: "GM Jeremy's Memphis Dice",
    edge: "#e8e6e0",
    material: "plastic",
    visibility: "hidden"
  };
  dice3d.addColorset({ ...base, name: `${MODULE_ID}-faces`, description: "Memphis Faces",
    background: "#f4f2ec", foreground: "#111111", outline: "#f4f2ec", texture: "none" }, "default");

  await dice3d.addTexture(`${MODULE_ID}-d4`, {
    name: "Memphis d4 Pattern",
    composite: "source-over",
    source: `modules/${MODULE_ID}/textures/d4-pattern.png`,
    bump: "",
    material: "plastic"
  });
  dice3d.addColorset({ ...base, name: `${MODULE_ID}-d4`, description: "Memphis d4",
    background: "#f4f2ec", foreground: "#111111", outline: "#f4f2ec", texture: `${MODULE_ID}-d4` }, "default");

  await dice3d.addDicePreset({ type: "d4", labels: ["1", "2", "3", "4"], system: SYSTEM.id, colorset: `${MODULE_ID}-d4` });
  for (const [type, labels] of Object.entries(DICE)) {
    await dice3d.addDicePreset({
      type,
      labels: labels.map(l => `${FACES}/${type}/${l}.png`),
      system: SYSTEM.id,
      colorset: `${MODULE_ID}-faces`
    });
  }
});
