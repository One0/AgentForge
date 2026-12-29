import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import {
  DEVELOPER_JOURNEY_SNAPSHOT,
  JOURNEY_ACHIEVEMENTS,
  JOURNEY_MISSIONS,
} from "@/features/developer-journey/journey-data";

describe("journey-data parity with docs/missions/PROGRESS.md", () => {
  const progressPath = resolve(process.cwd(), "../../docs/missions/PROGRESS.md");
  const markdown = readFileSync(progressPath, "utf-8");

  it("matches Developer Level and Verified XP header in PROGRESS.md", () => {
    expect(markdown).toContain(
      `**Developer Level:** Level ${DEVELOPER_JOURNEY_SNAPSHOT.level} (${DEVELOPER_JOURNEY_SNAPSHOT.rank})`,
    );
    expect(markdown).toContain(
      `**Verified XP:** \`${DEVELOPER_JOURNEY_SNAPSHOT.verifiedXp} XP\``,
    );
  });

  it("matches all PASS mission row IDs listed in PROGRESS.md", () => {
    const trackerSection = markdown.split("## Mission Tracker")[1]?.split("## Achievements")[0] ?? "";
    const passIdsFromDoc = trackerSection
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line.startsWith("|") && !line.startsWith("| ID ") && !line.startsWith("| :---"))
      .map((line) => line.split("|").map((cell) => cell.trim()))
      .filter((cells) => cells[4] === "PASS")
      .map((cells) => cells[1]);

    const passIdsFromData = JOURNEY_MISSIONS.filter((m) => m.status === "PASS").map((m) => m.id);
    expect(passIdsFromData).toEqual(passIdsFromDoc);
  });

  it("matches all internal achievement titles listed in PROGRESS.md", () => {
    const achievementsSection = markdown.split("## Achievements")[1] ?? "";
    const titlesFromDoc: string[] = [];
    const pattern = /\*([^*]+)\*/g;
    let match: RegExpExecArray | null = pattern.exec(achievementsSection);
    while (match !== null) {
      const captured = match[1];
      if (captured) {
        titlesFromDoc.push(captured.trim());
      }
      match = pattern.exec(achievementsSection);
    }

    expect(JOURNEY_ACHIEVEMENTS.map((a) => a.title)).toEqual(titlesFromDoc);
    expect(titlesFromDoc.length).toBe(32);
  });
});
