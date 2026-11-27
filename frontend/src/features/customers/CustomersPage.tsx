import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import { Card, Loaded, PageHeader } from "../../shared/ui/ui";
import { useCustomer } from "./api";
import { CustomerDetail } from "./components/CustomerDetail";
import { CustomerList } from "./components/CustomerList";

export default function CustomersPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  // Filters live in the URL (?segment=2&page=3) so a view can be bookmarked or shared.
  const [params, setParams] = useSearchParams();
  const selectedId = id ? Number(id) : undefined;
  const detail = useCustomer(selectedId);

  const change = (key: string, value: number) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, String(value));
    else next.delete(key);
    if (key !== "page") next.delete("page"); // a new filter starts at the first page
    setParams(next);
  };

  return (
    <>
      <PageHeader title="Customers & offers">
        Pick a customer to see how they shop and which offers were prepared for them.
      </PageHeader>
      <div className="split">
        <div>
          <CustomerList
            state={{
              segmentId: Number(params.get("segment") ?? 0),
              storeId: Number(params.get("store") ?? 0),
              lapsing: params.get("lapsing") === "1",
              page: Number(params.get("page") ?? 0),
            }}
            onChange={change}
            selectedId={selectedId}
            onSelect={(customerId) => navigate({ pathname: `/customers/${customerId}`, search: params.toString() })}
          />
        </div>
        <div>
          {selectedId === undefined ? (
            <Card><p className="state">Select a customer from the list.</p></Card>
          ) : (
            <Loaded query={detail}>{(c) => <CustomerDetail customer={c} />}</Loaded>
          )}
        </div>
      </div>
    </>
  );
}
