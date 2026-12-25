/** Minutes to read a post, at 220 words a minute. Code blocks are left out. */
export function readingTime(body = ""): number {
  const words = body
    .replace(/```[\s\S]*?```/g, "")
    .replace(/<[^>]+>/g, "")
    .replace(/^import .*$/gm, "")
    .split(/\s+/)
    .filter(word => /\w/.test(word)).length;
  return Math.max(1, Math.round(words / 220));
}
