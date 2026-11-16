/**
 * M10 — Aptitude / OA Engine · public surface.
 *
 * Anything not exported here is private to this module. Platform_Shell mounts `m10Routes` (/oa).
 */

export { m10Routes } from "./routes";
export { useRecent } from "./api";
export type { Analysis, AttemptState } from "./types";
