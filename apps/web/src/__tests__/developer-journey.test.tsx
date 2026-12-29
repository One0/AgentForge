import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DeveloperJourney } from "@/widgets/developer-journey/developer-journey";

describe("DeveloperJourney", () => {
  it("renders summary KPIs, filters missions, and switches between Releases and Achievements", () => {
    render(<DeveloperJourney />);

    expect(screen.getByText("LEVEL 20 • 6700 XP")).toBeInTheDocument();
    expect(screen.getByText("Engineering Release Captain")).toBeInTheDocument();
    expect(screen.getByText(/Audit Note:/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "v0.4.0" }));
    expect(
      screen.getByText(/Engineering: GitHub Center/i),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Genesis v0.1.0 Foundation/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Releases \(4\)/i }));
    expect(
      screen.getByText("Engineering Workspace, Egress Isolation & Retina Showcase"),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Achievements \(32\)/i }));
    fireEvent.click(screen.getByRole("button", { name: "All Eras" }));
    fireEvent.click(screen.getByRole("button", { name: "Release" }));
    expect(screen.getByText("v0.4.0 Release Captain")).toBeInTheDocument();
    expect(screen.queryByText("Repo Watchkeeper")).not.toBeInTheDocument();

    const search = screen.getByLabelText("Filter missions or achievements");
    fireEvent.change(search, { target: { value: "Genesis" } });
    expect(screen.getByText("Genesis Release Master")).toBeInTheDocument();
    expect(screen.queryByText("v0.4.0 Release Captain")).not.toBeInTheDocument();
  });
});
