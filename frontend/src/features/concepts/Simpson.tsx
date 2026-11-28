import { useState } from "react";

import { Lesson, Slider } from "./Parts";

// Share of shoppers who buy, by store type and whether they got a coupon.
const RATES = { city: { coupon: 0.12, none: 0.1 }, suburb: { coupon: 0.34, none: 0.3 } };
const SHOPPERS = 1000;

export function SimpsonSimulator() {
  const [couponCity, setCouponCity] = useState(80);   // % of coupons handed out in city stores
  const plainCity = 100 - couponCity;
  const overall = (kind: "coupon" | "none", city: number) =>
    (RATES.city[kind] * city + RATES.suburb[kind] * (100 - city)) / 100;
  const withCoupon = overall("coupon", couponCity);
  const without = overall("none", plainCity);
  const rows = [
    { name: "City stores", a: RATES.city.coupon, b: RATES.city.none, na: couponCity, nb: plainCity },
    { name: "Suburb stores", a: RATES.suburb.coupon, b: RATES.suburb.none, na: 100 - couponCity, nb: 100 - plainCity },
  ];
  const share = (v: number) => `${(v * 100).toFixed(1)}%`;

  return (
    <>
      <div className="filters">
        <Slider label="Coupons handed out in city stores" value={couponCity} min={5} max={95} onChange={setCouponCity} show={`${couponCity}%`} />
      </div>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Share who buy</th><th className="right">With coupon</th><th className="right">Without coupon</th><th>Coupon looks</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td className="right">{share(r.a)} <small className="muted">of {(r.na * SHOPPERS) / 100}</small></td>
                <td className="right">{share(r.b)} <small className="muted">of {(r.nb * SHOPPERS) / 100}</small></td>
                <td className="good">better</td>
              </tr>
            ))}
            <tr className="selected">
              <td>All stores together</td>
              <td className="right">{share(withCoupon)}</td>
              <td className="right">{share(without)}</td>
              <td className={withCoupon > without ? "good" : "bad"}>{withCoupon > without ? "better" : "worse"}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <Lesson
        see="The coupon helps in both kinds of store. Yet the total can say it hurts, because most coupon shoppers are in city stores, where fewer people buy anyway."
        tryThis="Move the slider to 50%: both groups of shoppers now have the same mix, and the total agrees with the parts."
        matters="Before comparing totals, ask whether the groups are alike. Random assignment in an A/B test is what guarantees it."
      />
    </>
  );
}
