import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ArchPanel from "../components/ArchPanel.jsx";
import { makeArchReview, makeArchRoster, mockFetch } from "./fixtures.js";

function baseRoutes() {
  return [
    ["GET", "/v1/arch/swarm", makeArchRoster()],
    ["POST", "/v1/arch/review", makeArchReview()],
  ];
}

describe("ArchPanel", () => {
  it("loads 60 agents and 30 demands, runs the swarm, and shows ranked demands with status", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch(baseRoutes());
    const { container } = render(<ArchPanel tenant="contoso" user="u_482" showToast={toast} />);

    await waitFor(() => expect(container.querySelectorAll(".arch-agent")).toHaveLength(60));
    await waitFor(() => expect(container.querySelectorAll(".arch-demand")).toHaveLength(30));
    expect(screen.getByRole("heading", { name: "60 architecture agents" })).toBeInTheDocument();
    expect(screen.getByText("20 shipped")).toBeInTheDocument();
    expect(screen.getByText("10 proposed")).toBeInTheDocument();
    expect(screen.getByText("A21 · Architecture demand 21")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Run 60 architects/i }));
    await screen.findByText("Swarm verdict");
    expect(document.querySelector(".vc-verdict-text").textContent).toMatch(/60 architecture agents \(21 high severity\) across 12 disciplines reviewed vtest/);
    expect(document.querySelector('[data-demand="A01"]').textContent).toMatch(/demand 10/);
    expect(screen.getByText(/Demanded by AR01/)).toBeInTheDocument();
    expect(screen.getByText(/run ars_test_run/)).toBeInTheDocument();
    expect(screen.getAllByText(/21 high severity/).length).toBeGreaterThan(0);
    expect(toast).toHaveBeenCalledWith(expect.stringMatching(/60 architecture agents reviewed; 30 demands ranked/), "ok");
    expect(container.querySelectorAll(".arch-demand")).toHaveLength(30);
    // A shipped row shows its doc path; a proposed row keeps the proposed pill.
    expect(screen.getAllByText(/docs\/architecture\/hld\.md/).length).toBeGreaterThan(0);
    expect(screen.getAllByText("proposed").length).toBeGreaterThan(0);
  });

  it("sends the focus text, shows a focus match, collapses to top 12, and expands back", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/arch/swarm", makeArchRoster()],
      ["POST", "/v1/arch/review", (_url, options) => makeArchReview({ focus: JSON.parse(options.body).focus, match: true })],
    ]);
    const { container } = render(<ArchPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await waitFor(() => expect(container.querySelectorAll(".arch-agent")).toHaveLength(60));

    await user.type(screen.getByLabelText(/Focus \(optional\)/i), "A25");
    await user.click(screen.getByRole("button", { name: /Run 60 architects/i }));
    await screen.findByText("Swarm verdict");
    const reviewCall = fetchMock.mock.calls.find(([url]) => url === "/v1/arch/review");
    expect(JSON.parse(reviewCall[1].body)).toEqual({ focus: "A25" });
    expect(screen.getByText("1 focus match(es)")).toBeInTheDocument();
    expect(container.querySelector(".arch-agent.is-focus").textContent).toContain("AR60");

    await user.click(screen.getByRole("button", { name: /Show top 12/i }));
    expect(container.querySelectorAll(".arch-agent")).toHaveLength(12);
    await user.click(screen.getByRole("button", { name: /Show all 60/i }));
    expect(container.querySelectorAll(".arch-agent")).toHaveLength(60);
  });

  it("shows an error, then clears the result and returns to the catalog", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ["GET", "/v1/arch/swarm", makeArchRoster()],
      ["POST", "/v1/arch/review", new Error("review failed")],
    ]);
    const { container } = render(<ArchPanel tenant="contoso" user="u_482" showToast={toast} />);
    await waitFor(() => expect(container.querySelectorAll(".arch-agent")).toHaveLength(60));
    await user.click(screen.getByRole("button", { name: /Run 60 architects/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("review failed");
    expect(toast).toHaveBeenCalledWith("review failed", "error");
    expect(screen.queryByText("Swarm verdict")).not.toBeInTheDocument();
  });

  it("keeps honest fallback pills when the roster request fails", async () => {
    mockFetch([["POST", "/v1/arch/review", makeArchReview()]]);
    render(<ArchPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    expect(await screen.findByText("60 agents")).toBeInTheDocument();
    expect(screen.getByText("30 demands")).toBeInTheDocument();
  });
});
