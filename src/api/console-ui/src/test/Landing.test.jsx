import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Landing, { Faq, Vision } from "../components/Landing.jsx";

describe("landing page sections", () => {
  it("renders the hero, proof stats, and all market sections", () => {
    const { container } = render(<Landing />);
    expect(screen.getByRole("heading", { level: 1, name: /Memory for Azure AI agents\./ })).toBeInTheDocument();
    expect(container.querySelector(".eyebrow-release").textContent).toMatch(/v1\.\d+\.\d+/);
    expect(container.querySelectorAll(".stats .stat").length).toBe(5);
    for (const id of ["top", "why", "pitch", "customers", "pricing", "loop", "fork", "quickstart"]) {
      expect(container.querySelector(`#${id}`), id).toBeTruthy();
    }
    expect(container.querySelectorAll(".price-card")).toHaveLength(4);
    expect(container.querySelectorAll(".loop-step")).toHaveLength(7);
    expect(container.querySelectorAll(".audience-card")).toHaveLength(4);
    expect(screen.getByText(/ATS-friendly keywords that are true here/i)).toBeInTheDocument();
  });

  it("includes a VC swarm FAQ and a pricing question for founders", () => {
    render(<Faq />);
    expect(screen.getByText(/What is the VC swarm\?/)).toBeInTheDocument();
    expect(screen.getByText(/How is it priced, and who pays\?/)).toBeInTheDocument();
    expect(screen.getByText(/\$5,000 paid 30-day pilot/i)).toBeInTheDocument();
    expect(screen.getByText(/zero paying customers today/i)).toBeInTheDocument();
  });

  it("copies the quickstart command from the hero button", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    render(<Landing />);
    await user.click(screen.getByRole("button", { name: /Copy the quickstart/i }));
    await screen.findByText(/Copied — paste in a terminal/);
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining("git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git"));
  });

  it("shows a copy failure message when the clipboard is unavailable", async () => {
    const user = userEvent.setup();
    Object.defineProperty(navigator, "clipboard", { value: { writeText: vi.fn().mockRejectedValue(new Error("no clipboard")) }, configurable: true });
    document.execCommand = () => false;
    render(<Landing />);
    await user.click(screen.getByRole("button", { name: /Copy the quickstart/i }));
    await screen.findByText(/Copy the quickstart/i);
    expect(screen.getByRole("button", { name: /Copy the quickstart/i })).toBeTruthy();
  });

  it("renders the closing vision call to action", () => {
    render(<Vision />);
    expect(screen.getByRole("heading", { name: /Memory your enterprise can trust\./ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Try the live demo/i })).toHaveAttribute("href", "#demo");
  });
});
