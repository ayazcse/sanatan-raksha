function titleCase(label: string): string {
  const spaced = label.replace(/_/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function BreakdownList({
  items,
  labelMap,
  emptyMessage = "No data yet.",
}: {
  items: { label: string; count: number }[];
  labelMap?: Record<string, string>;
  emptyMessage?: string;
}) {
  if (items.length === 0) {
    return <p className="text-sm text-ivory-300/60">{emptyMessage}</p>;
  }
  const max = Math.max(1, ...items.map((i) => i.count));
  return (
    <ul className="space-y-2.5">
      {items.map((item) => (
        <li key={item.label} className="flex items-center gap-3">
          <span className="w-40 flex-shrink-0 truncate text-sm text-ivory-200">
            {labelMap?.[item.label] ?? titleCase(item.label)}
          </span>
          <div className="h-2 flex-1 rounded-full bg-navy-700">
            <div
              className="h-2 rounded-full bg-saffron-500"
              style={{ width: `${Math.max(4, (item.count / max) * 100)}%` }}
            />
          </div>
          <span className="w-8 flex-shrink-0 text-right text-sm text-ivory-300">{item.count}</span>
        </li>
      ))}
    </ul>
  );
}
