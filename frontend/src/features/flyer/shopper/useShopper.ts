// Everything else the pretend shopper chooses: who they are, their branch, activated deals, orders.

import { usePersisted } from "../../../shared/lib/usePersisted";

export interface PracticeOrder { code: string; store: string; slot: string; items: number; total: number; saved: number }

export function useShopper() {
  const [customerId, setCustomerId] = usePersisted<number | null>("gi-shopper", null);
  const [storeId, setStoreId] = usePersisted<number | null>("gi-branch", null);
  const [activated, setActivated] = usePersisted<string[]>("gi-activated", []);
  const [orders, setOrders] = usePersisted<PracticeOrder[]>("gi-orders", []);

  return {
    customerId, setCustomerId, storeId, setStoreId, orders,
    isActive: (key: string) => activated.includes(key),
    activate: (key: string) => setActivated((current) => [...current, key]),
    addOrder: (order: PracticeOrder) => setOrders((current) => [order, ...current].slice(0, 5)),
  };
}

export type Shopper = ReturnType<typeof useShopper>;
