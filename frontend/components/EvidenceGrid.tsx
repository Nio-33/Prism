"use client";

import type { CheckResultDetail } from "@/lib/types";
import { CarbonCard } from "./evidence/CarbonCard";
import { CookiesCard } from "./evidence/CookiesCard";
import { DNSCard } from "./evidence/DNSCard";
import { DNSRecordsCard } from "./evidence/DNSRecordsCard";
import { HTTPHeadersCard } from "./evidence/HTTPHeadersCard";
import { HeadersCard } from "./evidence/HeadersCard";
import { OGAssetsCard } from "./evidence/OGAssetsCard";
import { RedirectsCard } from "./evidence/RedirectsCard";
import { ServerInfoCard } from "./evidence/ServerInfoCard";
import { SSLCertCard } from "./evidence/SSLCertCard";
import { TLSCard } from "./evidence/TLSCard";
import { TechStackCard } from "./evidence/TechStackCard";
import { TrackersCard } from "./evidence/TrackersCard";
import { WhoisCard } from "./evidence/WhoisCard";

/**
 * Grid of evidence cards rendered below the grade + findings list.
 *
 * Sources every card from a check's `raw_data` — there's no extra scanning,
 * just a different visualization of data we already collected. New evidence
 * cards are added by writing a new component and a new line in `byId` below.
 */
export function EvidenceGrid({ checks }: { checks: CheckResultDetail[] }) {
  const byId = Object.fromEntries(
    checks.map((c) => [c.check_id, c.raw_data ?? null]),
  );

  return (
    <div>
      <h2 className="text-sm uppercase tracking-wider text-white/40 mb-4">
        Evidence
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <ServerInfoCard
          data={byId["infrastructure.server_location"] as never}
        />
        <WhoisCard data={byId["infrastructure.whois"] as never} />
        <SSLCertCard data={byId["security.cert"] as never} />
        <TLSCard data={byId["security.tls"] as never} />
        <DNSCard data={byId["security.dns"] as never} />
        <DNSRecordsCard data={byId["infrastructure.dns_records"] as never} />
        <HeadersCard
          s={{
            hsts: byId["security.hsts"] as never,
            csp: byId["security.csp"] as never,
            frame_options: byId["security.frame_options"] as never,
            content_type_options: byId["security.content_type_options"] as never,
            referrer_policy: byId["security.referrer_policy"] as never,
            permissions_policy: byId["security.permissions_policy"] as never,
            cors: byId["security.cors"] as never,
          }}
        />
        <HTTPHeadersCard data={byId["infrastructure.http_headers"] as never} />
        <CookiesCard data={byId["security.cookies"] as never} />
        <TechStackCard
          techStack={byId["infrastructure.tech_stack"] as never}
          cdn={byId["infrastructure.cdn"] as never}
        />
        <RedirectsCard data={byId["infrastructure.redirects"] as never} />
        <CarbonCard data={byId["hygiene.carbon"] as never} />
        <OGAssetsCard data={byId["hygiene.og_assets"] as never} />
        <TrackersCard data={byId["hygiene.trackers"] as never} />
      </div>
    </div>
  );
}
