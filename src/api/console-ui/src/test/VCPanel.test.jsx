import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import VCPanel from "../components/VCPanel.jsx";
import { makeCritiqueResult, makeCritic, makeFeature, makeFeatureRun, mockFetch } from "./fixtures.js";

function baseRoutes() {
  return [
    ["GET", "/v1/vc/swarm", { roster: Array.from({ length: 50 }, (_, i) => makeCritic(i + 1)), critics: 50, features: 50 }],
    ["GET", "/v1/vc/features", { total: 50, features: Array.from({ length: 50 }, (_, i) => makeFeature(i + 1)) }],
    ["POST", "/v1/vc/critique", makeCritiqueResult()],
    ["POST", /\/v1\/vc\/features\/V\d+\/run/, (url) => makeFeatureRun(url.split("/")[4])],
  ];
}

describe("VCPanel", () => {
  it("loads 50 critics and 50 features, runs the swarm, and shows ranked demand", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch(baseRoutes());
    const { container } = render(<VCPanel tenant="contoso" user="u_482" showToast={toast} />);

    await waitFor(() => expect(container.querySelectorAll(".vc-feature")).toHaveLength(50));
    await waitFor(() => expect(container.querySelectorAll(".vc-critic")).toHaveLength(50));
    expect(screen.getByText(/The 50-feature catalog/i)).toBeInTheDocument();
    expect(screen.getByText(/50 VC critic agents/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    await screen.findByText("Swarm verdict");
    expect(document.querySelector(".vc-verdict-text").textContent).toMatch(/50 critics \(21 high severity\) reviewed vtest/i);
    expect(screen.getByText(/demand 10/)).toBeInTheDocument();
    expect(screen.getByText(/Demanded by C01/)).toBeInTheDocument();
    expect(screen.getByText(/run vcs_test_run/)).toBeInTheDocument();
    expect(toast).toHaveBeenCalledWith(expect.stringMatching(/50 critics reviewed; 50 demands ranked/), "ok");
    expect(container.querySelectorAll(".vc-feature")).toHaveLength(50);
  });

  it("sends the focus text and shows a focus match", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/vc/swarm", { roster: Array.from({ length: 50 }, (_, i) => makeCritic(i + 1)) }],
      ["GET", "/v1/vc/features", { total: 50, features: Array.from({ length: 50 }, (_, i) => makeFeature(i + 1)) }],
      ["POST", "/v1/vc/critique", (_url, options) => makeCritiqueResult({ focus: JSON.parse(options.body).focus, match: true })],
    ]);
    render(<VCPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await user.type(screen.getByLabelText(/Focus \(optional\)/i), "traction");
    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    await screen.findByText("Swarm verdict");
    const critiqueCall = fetchMock.mock.calls.find(([url]) => url === "/v1/vc/critique");
    expect(JSON.parse(critiqueCall[1].body)).toEqual({ focus: "traction" });
    expect(screen.getByText("1 focus match(es)")).toBeInTheDocument();
    const focusCritic = document.querySelector(".vc-critic.is-focus");
    expect(focusCritic).toBeTruthy();
    expect(focusCritic.textContent).toContain("C50");
  });

  it("runs a feature from its row and shows headline, metrics, output, and caveat", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    const fetchMock = mockFetch(baseRoutes());
    const { container } = render(<VCPanel tenant="contoso" user="u_482" showToast={toast} />);
    await waitFor(() => expect(container.querySelectorAll(".vc-feature")).toHaveLength(50));

    await user.click(document.querySelector("#vc-run-V12"));
    await screen.findByText(/F62 · Security and compliance · P3/i);
    expect(screen.getByRole("heading", { name: "Data residency guard" })).toBeInTheDocument();
    const resultPanel = document.querySelector(".vc-feature-result");
    expect(resultPanel.textContent).toMatch(/Refused: EU data in eastus/);
    expect(resultPanel.textContent).toMatch(/allowed: false/);
    expect(resultPanel.textContent).toMatch(/Allowed regions: swedencentral, westeurope/);
    expect(resultPanel.textContent).toMatch(/not verified/i);
    expect(toast).toHaveBeenCalledWith("V12 Data residency guard: run complete", "ok");
    const runCall = fetchMock.mock.calls.find(([url]) => url === "/v1/vc/features/V12/run");
    expect(JSON.parse(runCall[1].body)).toEqual({ inputs: {} });

    await user.click(screen.getByRole("button", { name: /Close result/i }));
    expect(screen.queryByRole("heading", { name: "Data residency guard" })).not.toBeInTheDocument();
  });

  it("runs a feature from a critic demand chip and collapses critics", async () => {
    const user = userEvent.setup();
    mockFetch(baseRoutes());
    const { container } = render(<VCPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await waitFor(() => expect(container.querySelectorAll(".vc-feature")).toHaveLength(50));
    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    await screen.findByText("Swarm verdict");

    await user.click(screen.getByRole("button", { name: /Show top 12/i }));
    expect(container.querySelectorAll(".vc-critic")).toHaveLength(12);
    await user.click(screen.getByRole("button", { name: /Show all 50/i }));
    expect(container.querySelectorAll(".vc-critic")).toHaveLength(50);

    const chip = document.querySelector(".vc-demand-chip");
    await user.click(chip);
    await screen.findByText(/run complete/i, { exact: false }).catch(() => {});
    await waitFor(() => expect(document.querySelector(".vc-feature-result")).toBeTruthy());
  });

  it("shows an inline alert and error toast when the swarm call fails", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ["GET", "/v1/vc/swarm", { roster: [] }],
      ["GET", "/v1/vc/features", { total: 0, features: [] }],
      ["POST", "/v1/vc/critique", { detail: "critique failed" }],
    ]);
    const fetchMock = vi.fn(async (url, options = {}) => {
      if (url === "/v1/vc/critique") return { ok: false, status: 500, statusText: "Error", text: async () => JSON.stringify({ detail: "critique failed" }) };
      return { ok: true, status: 200, statusText: "OK", text: async () => JSON.stringify(url === "/v1/vc/swarm" ? { roster: [] } : { features: [] }) };
    });
    void fetchMock;
    vi.stubGlobal("fetch", fetchMock);
    render(<VCPanel tenant="contoso" user="u_482" showToast={toast} />);
    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("critique failed");
    expect(toast).toHaveBeenCalledWith("critique failed", "error");
    expect(screen.getByText("50 critics")).toBeInTheDocument();
  });

  it("clears a result and error state", async () => {
    const user = userEvent.setup();
    mockFetch(baseRoutes());
    render(<VCPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    await screen.findByText("Swarm verdict");
    await user.click(screen.getByRole("button", { name: "Clear" }));
    expect(screen.queryByText("Swarm verdict")).not.toBeInTheDocument();
  });

  it("shows an error toast when a feature run fails", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ["GET", "/v1/vc/swarm", { roster: [] }],
      ["GET", "/v1/vc/features", { total: 1, features: [makeFeature(1)] }],
      ["POST", /\/v1\/vc\/features\/V\d+\/run/, { detail: "boom" }],
    ]);
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url) => {
        if (url === "/v1/vc/swarm") return { ok: true, status: 200, statusText: "OK", text: async () => JSON.stringify({ roster: [] }) };
        if (url === "/v1/vc/features") return { ok: true, status: 200, statusText: "OK", text: async () => JSON.stringify({ features: [makeFeature(1)] }) };
        return { ok: false, status: 500, statusText: "Error", text: async () => JSON.stringify({ detail: "boom" }) };
      })
    );
    render(<VCPanel tenant="contoso" user="u_482" showToast={toast} />);
    await user.click(await screen.findByRole("button", { name: "Run" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("boom");
    expect(toast).toHaveBeenCalledWith("boom", "error");
  });
});
