import Link from "next/link";
import { ScanLiveView } from "./ScanLiveView";
import { PrismLogo } from "@/components/PrismLogo";
import { getScan } from "@/lib/api";

export default async function ScanPage({
  params,
}: {
  params: Promise<{ scan_id: string }>;
}) {
  const { scan_id } = await params;
  const initial = await getScan(scan_id).catch(() => null);

  if (!initial) {
    return (
      <main className="relative z-10 min-h-screen flex items-center justify-center">
        <div className="text-center">
          <p className="text-white/60">Scan not found.</p>
          <Link href="/" className="mt-4 inline-block text-accent hover:underline">
            Start a new scan
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="relative z-10 min-h-screen">
      <header className="px-8 py-6 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3">
          <PrismLogo size={28} />
          <span className="font-semibold tracking-tight">Prism</span>
        </Link>
        <Link
          href="/"
          className="px-4 py-2 bg-accent text-ink font-semibold rounded-md hover:bg-accent-dim transition-colors text-sm"
        >
          + New scan
        </Link>
      </header>

      <ScanLiveView scanId={scan_id} initial={initial} />
    </main>
  );
}
