export const ID_PATTERN = /^[a-z0-9-]{3,40}$/;
export const ACHIEVEMENT_ID_PATTERN = /^[a-z0-9_-]{1,48}$/;
export const VERSION_PATTERN = /^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$/;

const RESERVED = /^(con|prn|aux|nul|com\d|lpt\d)(\.|$)/i;

/** Returns why a package or zip path is unsafe, or null when it is fine on Windows and Linux. */
export function unsafePathReason(p: string): string | null {
  if (typeof p !== 'string' || !p) return 'empty path';
  if (p.length > 240) return 'path too long';
  if (p.includes('\\')) return 'backslash in path';
  if (p.startsWith('/')) return 'absolute path';
  if (/[\x00-\x1f\x7f<>:"|?*]/.test(p)) return 'illegal character in path';
  for (const part of p.split('/')) {
    if (part === '' || part === '.' || part === '..') return 'illegal path segment';
    if (/[. ]$/.test(part)) return 'path segment ends in a dot or space';
    if (RESERVED.test(part)) return 'reserved Windows name';
  }
  return null;
}
