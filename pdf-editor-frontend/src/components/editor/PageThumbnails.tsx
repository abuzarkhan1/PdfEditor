import { assetUrl } from "../../api/client";
import type { PageStructure } from "../../types/page";

interface PageThumbnailsProps {
  pages: PageStructure[];
  selectedPage: number;
  onSelectPage: (page: number) => void;
}

export function PageThumbnails({ pages, selectedPage, onSelectPage }: PageThumbnailsProps) {
  return (
    <aside className="overflow-auto border-r border-slate-900 bg-slate-950/20 p-3">
      <div className="space-y-3">
        {pages.map((page) => (
          <button
            key={page.page_number}
            className={`thumbnail-button ${selectedPage === page.page_number ? "is-selected" : ""}`}
            onClick={() => onSelectPage(page.page_number)}
            title={`Page ${page.page_number}`}
          >
            <img src={assetUrl(page.thumbnail_url)} alt={`Page ${page.page_number}`} draggable={false} />
            <span>Page {page.page_number}</span>
          </button>
        ))}
      </div>
    </aside>
  );
}

