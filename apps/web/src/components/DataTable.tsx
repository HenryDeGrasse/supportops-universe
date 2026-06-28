import type { ReactNode } from "react";

export function DataTable<T extends { id: string }>({
  columns,
  rows,
  testId
}: {
  columns: Array<[string, (row: T) => ReactNode]>;
  rows: T[];
  testId: string;
}) {
  return (
    <table data-testid={testId}>
      <thead>
        <tr>{columns.map(([label]) => <th key={label}>{label}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id}>
            {columns.map(([label, render]) => <td key={label}>{render(row)}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
