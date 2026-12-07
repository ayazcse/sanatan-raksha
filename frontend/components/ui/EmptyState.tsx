export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-sm border border-dashed border-brass-400/30 px-6 py-14 text-center">
      <p className="font-display text-lg font-semibold text-ivory-100">{title}</p>
      <p className="mx-auto mt-2 max-w-md text-sm text-ivory-300">{description}</p>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-sm border border-red-800/40 bg-red-950/20 px-6 py-8 text-center text-sm text-red-300">
      {message}
    </div>
  );
}
