export function SearchBox({ value, onChange, testId }: { value: string; onChange: (value: string) => void; testId: string }) {
  return (
    <input
      data-testid={testId}
      className="search"
      placeholder="Search"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    />
  );
}
