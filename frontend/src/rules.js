export const canBook = (event, now) =>
  event.seats_available > 0 && Date.parse(event.starts_at) > now;
export const canCancel = (receipt, now) =>
  receipt.status === "confirmed" && Date.parse(receipt.starts_at) > now;

export function requestFilters(filters) {
  const query = new URLSearchParams();
  for (const [key, raw] of Object.entries(filters)) {
    const value = raw.trim();
    if (!value) continue;
    if (key === "date_from" || key === "date_to") {
      const [year, month, day] = value.split("-").map(Number);
      const bound = new Date(year, month - 1, day);
      if (key === "date_to") bound.setHours(23, 59, 59, 999);
      query.set(key, bound.toISOString().replace(".999Z", ".999999Z"));
    } else query.set(key, value);
  }
  return query;
}

export function due(price, count) {
  return (Math.round(Number(price) * 100) * count) / 100;
}

const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});
const dateFormat = new Intl.DateTimeFormat(undefined, {
  weekday: "short",
  day: "numeric",
  month: "short",
  year: "numeric",
});
const timeFormat = new Intl.DateTimeFormat(undefined, {
  hour: "numeric",
  minute: "2-digit",
});
export const rupees = (value) => currency.format(value);
export const dateLabel = (iso) => dateFormat.format(new Date(iso));
export const timeLabel = (iso) => timeFormat.format(new Date(iso));
export const localDateTime = (iso) => {
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
};
