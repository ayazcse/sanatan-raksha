import { getPlatformStats } from "@/lib/api";
import { StatTile } from "@/components/ui/Card";

export async function StatsStrip() {
  const stats = await getPlatformStats();

  if (!stats) {
    return (
      <div className="rounded-sm border border-brass-400/20 bg-navy-800/60 px-6 py-5 text-sm text-ivory-300">
        Live platform statistics are temporarily unavailable. They are calculated directly from our
        database and shown only once the API is reachable — never estimated.
      </div>
    );
  }

  const isEarlyStage = stats.total_temples_tracked + stats.legal_resources + stats.verified_organisations < 5;

  return (
    <div>
      <div className="grid grid-cols-2 gap-x-8 gap-y-7 sm:grid-cols-4">
        <StatTile value={stats.verified_temples} label="Verified temple records" />
        <StatTile value={stats.legal_resources} label="Legal awareness entries" />
        <StatTile value={stats.verified_organisations} label="Verified organisations" />
        <StatTile value={stats.resolved_reports} label="Resolved community reports" />
      </div>
      {isEarlyStage && (
        <p className="mt-5 text-xs text-ivory-300/60">
          Sanatan Raksha is newly launched — these figures grow as temple trusts, researchers and
          verified contributors add source-backed records.
        </p>
      )}
    </div>
  );
}
