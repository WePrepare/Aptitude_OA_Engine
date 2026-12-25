/**
 * A label over a title that only repeats it: "Quantitative ability" above "Quantitative Ability" on the
 * start and result cards (21 Dec live run, #92). Undefined when the two say the same words.
 */
export function unlessSame(label: string | null | undefined, title: string): string | undefined {
  if (!label) return undefined;
  const words = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  return words(label) === words(title) ? undefined : label;
}

/** The keys that choose an option, from the options this question has: most verbal questions go up to E. */
export function keysHint(letters: string[]): string {
  return `A to ${letters[letters.length - 1]} (or 1 to ${letters.length})`;
}
