import { Loaded, PageHeader } from "../../shared/ui/ui";
import { useForecastQuality, useOfferSummary, useSegmentationReport } from "./api";
import { ForecastQuality } from "./components/ForecastQuality";
import { OfferQuality } from "./components/OfferQuality";
import { SegmentationQuality } from "./components/SegmentationQuality";

export default function ModelQualityPage() {
  const forecast = useForecastQuality();
  const segmentation = useSegmentationReport();
  const offers = useOfferSummary();

  return (
    <>
      <PageHeader title="Model quality">
        How good are the three models, measured on data they did not see during training?
      </PageHeader>
      <Loaded query={forecast}>{(data) => <ForecastQuality {...data} />}</Loaded>
      <Loaded query={segmentation}>{(report) => <SegmentationQuality report={report} />}</Loaded>
      <Loaded query={offers}>{(summary) => <OfferQuality summary={summary} />}</Loaded>
    </>
  );
}
