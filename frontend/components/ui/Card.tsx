import clsx from "clsx";

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={clsx(
        "rounded-sm border border-brass-400/20 bg-navy-800/60 p-6",
        className
      )}
    >
      {children}
    </div>
  );
}

export function StatTile({ value, label }: { value: string | number; label: string }) {
  return (
    <div className="border-l-2 border-saffron-500 pl-4">
      <div className="font-display text-3xl text-ivory-100 sm:text-4xl">{value}</div>
      <div className="mt-1 text-sm text-ivory-300">{label}</div>
    </div>
  );
}

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "verified" | "pending" | "rejected";
  children: React.ReactNode;
}) {
  const tones: Record<string, string> = {
    neutral: "bg-navy-700 text-ivory-200 border-brass-400/30",
    verified: "bg-verdigris-700/40 text-verdigris-400 border-verdigris-500/40",
    pending: "bg-saffron-700/20 text-saffron-200 border-saffron-500/40",
    rejected: "bg-red-950/40 text-red-300 border-red-800/50",
  };
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded-sm border px-2.5 py-0.5 text-xs font-medium",
        tones[tone]
      )}
    >
      {children}
    </span>
  );
}
