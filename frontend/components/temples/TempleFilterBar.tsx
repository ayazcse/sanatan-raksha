"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { inputClasses } from "@/components/ui/FormField";
import { Button } from "@/components/ui/Button";
import { HERITAGE_CATEGORY_LABELS } from "@/lib/temples-api";

export function TempleFilterBar() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [q, setQ] = useState(searchParams.get("q") ?? "");
  const [state, setState] = useState(searchParams.get("state") ?? "");
  const [category, setCategory] = useState(searchParams.get("heritage_category") ?? "");

  function applyFilters(e: React.FormEvent) {
    e.preventDefault();
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (state) params.set("state", state);
    if (category) params.set("heritage_category", category);
    router.push(`/temples?${params.toString()}`);
  }

  return (
    <form onSubmit={applyFilters} className="grid gap-4 sm:grid-cols-[1.4fr_1fr_1fr_auto]">
      <input
        aria-label="Search temple name"
        placeholder="Search by temple name…"
        className={inputClasses}
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      <input
        aria-label="Filter by state"
        placeholder="State"
        className={inputClasses}
        value={state}
        onChange={(e) => setState(e.target.value)}
      />
      <select
        aria-label="Filter by heritage category"
        className={inputClasses}
        value={category}
        onChange={(e) => setCategory(e.target.value)}
      >
        <option value="">All categories</option>
        {Object.entries(HERITAGE_CATEGORY_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <Button type="submit">Search</Button>
    </form>
  );
}
