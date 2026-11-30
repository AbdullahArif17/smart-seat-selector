import { Suspense } from "react";
import { VenueWorkspace } from "@/components/VenueWorkspace";

async function VenueParamLoader({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const venueId = Number(id) || 1;
  return <VenueWorkspace initialVenueId={venueId} />;
}

export default function VenueDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#F5F7FA] p-10 text-center text-sm text-slate-500">
          Loading venue workspace...
        </div>
      }
    >
      <VenueParamLoader params={params} />
    </Suspense>
  );
}
