import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ATS_KEYWORDS, Customers, ForkSection, LoopSection, PRICING_TIERS, Pitch, Pricing } from "../components/PitchSections.jsx";

describe("pitch, customers, and pricing sections", () => {
  it("defines four proposed pricing tiers with honest framing", () => {
    expect(PRICING_TIERS).toHaveLength(4);
    expect(PRICING_TIERS.map((t) => t.name)).toEqual(["Community", "Paid pilot", "Team", "Enterprise"]);
    expect(PRICING_TIERS.map((t) => t.price)).toEqual(["$0", "$5,000", "$1,500", "$40,000+"]);
    expect(PRICING_TIERS.filter((t) => t.featured).map((t) => t.name)).toEqual(["Paid pilot"]);
    for (const tier of PRICING_TIERS) {
      expect(tier.points.length).toBeGreaterThanOrEqual(4);
      expect(tier.bestFor.length).toBeGreaterThan(10);
      expect(tier.href).toMatch(/^https:\/\//);
    }
  });

  it("renders the YC-style pitch with honest traction", () => {
    render(<Pitch />);
    expect(screen.getByRole("heading", { name: /Agents remember\. Enterprises scale\. Here is the business\./ })).toBeInTheDocument();
    expect(screen.getByText(/governed memory and trust layer for Azure AI agents/i)).toBeInTheDocument();
    expect(screen.getByText(/No paying customers yet/i)).toBeInTheDocument();
    expect(screen.getByText(/Three design partners for a 30-day paid pilot/i)).toBeInTheDocument();
    expect(screen.getByText(/Open-core: the MIT core stays free/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /founder brief/i })).toHaveAttribute("href", expect.stringContaining("founder-brief.md"));
  });

  it("renders four customer segments with buyer, pain, and outcome", () => {
    render(<Customers />);
    expect(screen.getByRole("heading", { name: /Four teams feel this pain first\./ })).toBeInTheDocument();
    expect(screen.getByText("AI-native product teams")).toBeInTheDocument();
    expect(screen.getByText("Finance, health, insurance, public sector")).toBeInTheDocument();
    expect(screen.getByText("System integrators and consultancies")).toBeInTheDocument();
    expect(screen.getByText("Learners, career switchers, indie builders")).toBeInTheDocument();
    const cards = document.querySelectorAll(".audience-card");
    expect(cards).toHaveLength(4);
    for (const card of cards) {
      expect(card.textContent).toMatch(/Buyer:/);
      expect(card.textContent).toMatch(/Pain:/);
      expect(card.textContent).toMatch(/What they get:/);
    }
  });

  it("renders pricing tiers and says the numbers are not validated", () => {
    render(<Pricing />);
    expect(screen.getByRole("heading", { name: /Open core today\. Paid pilot, then a controls plane\./ })).toBeInTheDocument();
    for (const tier of PRICING_TIERS) {
      expect(screen.getByText(tier.name, { selector: ".price-name" })).toBeInTheDocument();
      expect(screen.getByText(tier.price)).toBeInTheDocument();
    }
    expect(screen.getByText(/not a validated market price and not a quote/i)).toBeInTheDocument();
    expect(screen.getByText(/\$18,000 annual contract value/i)).toBeInTheDocument();
    expect(screen.getByText(/zero paying customers today/i)).toBeInTheDocument();
    expect(screen.getAllByText(/start here/i)).toHaveLength(1);
    expect(document.querySelectorAll(".price-card")).toHaveLength(4);
  });

  it("renders the seven-step agent loop and marks the tool loop as roadmap", () => {
    const { container } = render(<LoopSection />);
    expect(screen.getByRole("heading", { name: /One bounded loop\. Every step visible\./ })).toBeInTheDocument();
    expect(container.querySelectorAll(".loop-step")).toHaveLength(7);
    for (const step of ["Receive", "Policy check", "Extract", "Remember", "Recall", "Context budget", "Answer and audit"]) {
      expect(screen.getByText(step)).toBeInTheDocument();
    }
    expect(screen.getByText(/Multi-agent handoff loop/)).toBeInTheDocument();
    expect(screen.getByText(/roadmap item R14/i)).toBeInTheDocument();
    expect(screen.getByText(/not claimed as a shipped feature/i)).toBeInTheDocument();
  });

  it("renders the student fork guide and ATS keywords", () => {
    const { container } = render(<ForkSection />);
    expect(screen.getByRole("heading", { name: /Fork it\. Learn the whole agent stack\./ })).toBeInTheDocument();
    expect(container.querySelectorAll(".fork-card")).toHaveLength(3);
    expect(screen.getByText(/git clone https:\/\/github.com\/NatwarUpadhyay\/azure-ecosphere.git && cd azure-ecosphere && make demo/)).toBeInTheDocument();
    expect(screen.getByText(/applicant tracking system \(ATS\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Claim only what you can run and explain in an interview/i)).toBeInTheDocument();
    expect(container.querySelectorAll(".ats-keywords .chip-static")).toHaveLength(ATS_KEYWORDS.length);
    for (const word of ["Agentic AI", "agent loop", "Model Context Protocol (MCP)", "multi-agent orchestration", "LLM evals", "FastAPI", "Vitest"]) {
      expect(ATS_KEYWORDS).toContain(word);
      expect(screen.getByText(word)).toBeInTheDocument();
    }
  });
});
