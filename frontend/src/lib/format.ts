export const MAX_AXIS_LABEL = 14;

export function truncateLabel(name: string): string {
  return name.length > MAX_AXIS_LABEL ? `${name.slice(0, MAX_AXIS_LABEL - 1)}…` : name;
}
