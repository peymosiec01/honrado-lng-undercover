const usd = new Intl.NumberFormat("en-NG", {
  style: "currency",
  currency: "USD",
  currencyDisplay: "code",
  minimumFractionDigits: 2,
});

const date = new Intl.DateTimeFormat("en-NG", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Africa/Lagos",
});

const dateTime = new Intl.DateTimeFormat("en-NG", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
  timeZone: "Africa/Lagos",
});

export function money(value: number | string): string {
  return usd.format(Number(value));
}

export function localDate(value: string): string {
  return date.format(new Date(value));
}

export function localDateTime(value: string): string {
  const isoValue = value.includes("T") ? value : `${value.replace(" ", "T")}Z`;
  return dateTime.format(new Date(isoValue));
}
