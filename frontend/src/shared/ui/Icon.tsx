// Our own small line icons and logo, drawn here so nothing has to be downloaded.

const PATHS = {
  upload: "M12 16V4m-5 5 5-5 5 5M4 15v5h16v-5",
  dice: "M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zm3.500 4.500h.01m7 0h.01m-3.510 3.500h.01m-3.510 3.500h.01m7 0h.01",
  report: "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h7",
  book: "M12 6c-2-1.600-5-2-8-1.500V19c3-.500 6 0 8 1.500 2-1.500 5-2 8-1.500V4.500c-3-.500-6-.100-8 1.500zm0 0v14.500",
  split: "M4 12h5l5-6h6m-11 6l5 6h6M17 3l3 3-3 3m0 6l3 3-3 3",
  calendar: "M4 6h16v15H4zM4 10h16M8 3v5m8-5v5M8 14h3m3 0h2m-8 3h3",
  home: "M3 11 12 4l9 7M5 10v10h14V10",
  quarter: "M4 20V10m6 10V4m6 16v-7m4 7H2",
  outlook: "M3 17l6-6 4 4 8-8m-6 0h6v6",
  target: "M12 3a9 9 0 1 0 9 9m-9-5a5 5 0 1 0 5 5m-5 0 8-8",
  board: "M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z",
  store: "M4 9l1-5h14l1 5M5 9v11h14V9M10 20v-6h4v6",
  tag: "M3 12V4h8l10 10-8 8zM7.5 8.5h.01",
  wave: "M3 12c3-8 6 8 9 0s6 8 9 0",
  people: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20c0-4 3-6 6-6s6 2 6 6M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14c2 1 3 3 3 6",
  person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM5 21c0-4 3-7 7-7s7 3 7 7",
  flask: "M9 3h6M10 3v6l-5 10a1.5 1.5 0 0 0 1.4 2h11.2a1.5 1.5 0 0 0 1.4-2L14 9V3M8 15h8",
  chat: "M4 5h16v11H9l-5 4z",
  table: "M3 5h18v14H3zM3 10h18M9 10v9",
  check: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4",
  database: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zm0 0v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
};

export type IconName = keyof typeof PATHS;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

/** Our own mark: a shopping basket holding a rising bar chart. Not anyone's trademark. */
export function Logo() {
  return (
    <svg className="logo" viewBox="0 0 40 40" aria-hidden="true">
      <rect width="40" height="40" rx="13" fill="#fff" />
      <path d="M13 19v-5M20 19v-9M27 19V7" stroke="#ff7900" strokeWidth="4" strokeLinecap="round" />
      <path d="M6 19h28l-3.4 12.4a3 3 0 0 1-2.9 2.2H12.3a3 3 0 0 1-2.9-2.2z" fill="#00315c" />
      <path d="M15.5 23.5v6M20 23.5v6M24.5 23.5v6" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}
