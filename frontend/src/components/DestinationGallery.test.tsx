import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { DestinationGallery } from "./DestinationGallery";
import * as api from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

describe("DestinationGallery", () => {
  it("renders images from the API", async () => {
    vi.spyOn(api, "fetchImages").mockResolvedValue([
      {
        url: "http://img/1",
        thumb: "http://img/1t",
        credit: "Photo by Jane",
        source_link: "http://src/1",
      },
    ]);
    render(<DestinationGallery destination="Kyoto" />);
    await waitFor(() => {
      const img = screen.getByRole("img");
      expect(img).toHaveAttribute("src", "http://img/1t");
    });
    expect(screen.getByRole("link")).toHaveAttribute("href", "http://src/1");
  });

  it("shows an empty state when no images", async () => {
    vi.spyOn(api, "fetchImages").mockResolvedValue([]);
    render(<DestinationGallery destination="Nowhereland" />);
    await waitFor(() => {
      expect(screen.getByText(/No photos found/i)).toBeInTheDocument();
    });
  });
});
