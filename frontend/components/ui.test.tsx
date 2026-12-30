// Phase C enforcement unit tests (D24 aria-invalid, D25 NaN guards, D26 nit).
// Run: npm run test:unit  (vitest + jsdom; browser e2e runs separately via Playwright)
import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { NumField, ResultTable } from "./ui";

afterEach(cleanup);

function setup(onChange = vi.fn(), extra: { error?: string } = {}) {
  const utils = render(
    <NumField label="Capacity" unit="kW" hint="Installed capacity" value={5} onChange={onChange} {...extra} />
  );
  const input = utils.container.querySelector("input") as HTMLInputElement;
  return { ...utils, input, onChange };
}

describe("NumField D25 — never propagate NaN", () => {
  it("clearing the field propagates 0, not NaN", () => {
    const { input, onChange } = setup();
    fireEvent.change(input, { target: { value: "" } });
    expect(onChange).toHaveBeenCalledWith(0);
    expect(onChange.mock.calls.some(([v]) => Number.isNaN(v))).toBe(false);
  });

  it("invalid entry marks aria-invalid until a valid number is entered", () => {
    const { input } = setup();
    fireEvent.change(input, { target: { value: "" } });
    expect(input.getAttribute("aria-invalid")).toBe("true");
    fireEvent.change(input, { target: { value: "42" } });
    expect(input.getAttribute("aria-invalid")).not.toBe("true");
  });

  it("valid typing still propagates the parsed number (regression guard)", () => {
    const { input, onChange } = setup();
    fireEvent.change(input, { target: { value: "7.5" } });
    expect(onChange).toHaveBeenCalledWith(7.5);
    expect(Number.isNaN(onChange.mock.calls.at(-1)?.[0])).toBe(false);
  });
});

describe("NumField D24 — field-level error association", () => {
  it("error prop renders role=alert text and wires aria-invalid + aria-describedby", () => {
    const { input } = setup(vi.fn(), { error: "Capacity must be positive" });
    const alert = screen.getByRole("alert");
    expect(alert.textContent).toContain("Capacity must be positive");
    expect(input.getAttribute("aria-invalid")).toBe("true");
    const describedBy = (input.getAttribute("aria-describedby") ?? "").split(" ");
    expect(describedBy).toContain(alert.id);
    expect(alert.id).not.toBe("");
  });

  it("hint remains associated via aria-describedby (regression guard)", () => {
    const { input } = setup();
    const hint = screen.getByText("Installed capacity");
    expect((input.getAttribute("aria-describedby") ?? "").split(" ")).toContain(hint.id);
  });
});

describe("ResultTable D26 nit — empty state", () => {
  it("renders a 'No data' row when rows is empty", () => {
    render(<ResultTable caption="Empty" head={["A", "B"]} rows={[]} />);
    expect(screen.getByText("No data")).toBeTruthy();
  });

  it("renders data rows without empty-state text (regression guard)", () => {
    render(<ResultTable caption="Full" head={["A", "B"]} rows={[["x", 1]]} />);
    expect(screen.queryByText("No data")).toBeNull();
    expect(screen.getByText("x")).toBeTruthy();
  });
});
