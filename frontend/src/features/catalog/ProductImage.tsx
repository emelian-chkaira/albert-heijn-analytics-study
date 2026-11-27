// A product photo from frontend/public/products (see CREDITS.md there), or a simple stand-in.

import { type ReactNode, useState } from "react";

export function ProductImage({ barcode, fallback }: { barcode: string; fallback: ReactNode }) {
  const [failed, setFailed] = useState<string>();
  if (!barcode || failed === barcode) return <span className="product-art" aria-hidden="true">{fallback}</span>;
  return (
    <img className="product-photo" src={`/products/${barcode}.jpg`} alt="" loading="lazy" onError={() => setFailed(barcode)} />
  );
}
