/* One Piece Grand Codex — Modular Data Store (Vault • v421)
 * Append verified canon entries to any array below; the One Piece UI renders them automatically.
 * Continuity tags: "Manga Canon" | "Anime Adaptation" | "Both" | "Film / Non-Canon" | "Research Pending"
 *
 * Entry shape (all fields optional except id & name):
 * {
 *   id: "op_char_luffy",
 *   name: "Monkey D. Luffy",
 *   alias: "Straw Hat Luffy",
 *   subtitle: "Captain of the Straw Hat Pirates",
 *   continuity: "Both",
 *   type: "Pirate",             // role, fruit type, sword grade, ship class, island type, etc.
 *   affiliation: "Straw Hat Pirates",
 *   bounty: "3,000,000,000 Berries",
 *   status: "Active",
 *   firstAppearance: "Chapter 1 / Episode 1",
 *   image: "",                  // verified HTTPS URL (rendered uncropped)
 *   summary: "",
 *   details: { key: "value" }, // shown inside the dossier modal
 *   tags: []
 * }
 */
window.ONE_PIECE_DATA_VERSION = 'v421';
window.ONE_PIECE_DATA = {
  meta: {
    version: 'v421',
    title: 'One Piece Grand Codex',
    subtitle: 'Dedicated standalone module — ready for incremental canon additions across characters, Devil Fruits, swords, ships, islands, crews & arcs.',
    updated: '2026-12-28',
    continuityPolicy: 'Manga Primary Canon (Eiichiro Oda) kept distinct from Anime Adaptation (Toei).'
  },
  characters: [],
  variants: [],
  devilFruits: [],
  weapons: [],
  ships: [],
  locations: [],
  crews: [],
  arcs: []
};
