const compactNumberFormatter = new Intl.NumberFormat("en", {
  notation: "compact",
  maximumFractionDigits: 1,
});

const relativeTimeFormatter = new Intl.RelativeTimeFormat("en", {
  numeric: "auto",
});

export function formatCompactNumber(value: number): string {
  return compactNumberFormatter.format(value);
}

export function formatRelativeTime(value: string | null): string {
  if (!value) return "Unknown";
  const target = new Date(value);
  if (Number.isNaN(target.getTime())) return "Unknown";

  const seconds = Math.round((target.getTime() - Date.now()) / 1_000);
  const ranges: ReadonlyArray<[Intl.RelativeTimeFormatUnit, number]> = [
    ["year", 60 * 60 * 24 * 365],
    ["month", 60 * 60 * 24 * 30],
    ["week", 60 * 60 * 24 * 7],
    ["day", 60 * 60 * 24],
    ["hour", 60 * 60],
    ["minute", 60],
  ];

  for (const [unit, secondsInUnit] of ranges) {
    if (Math.abs(seconds) >= secondsInUnit) {
      return relativeTimeFormatter.format(
        Math.round(seconds / secondsInUnit),
        unit,
      );
    }
  }
  return relativeTimeFormatter.format(seconds, "second");
}
