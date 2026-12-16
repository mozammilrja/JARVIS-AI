import { Button, Input } from "@jarvis/ui";
import { Bookmark, Search } from "lucide-react";
import { useId, useState } from "react";
import { StatePanel } from "@jarvis/ui";
import { Page } from "../../app/shell/Page";
import { FilteredItems, useIntelItems } from "./items";

export default function BookmarksPage() {
  const id = useId();
  const [draft, setDraft] = useState("");
  const [q, setQ] = useState("");
  const items = useIntelItems({ q, bookmarked: true, limit: 200 });
  return (
    <Page title="Bookmarks" subtitle="SCR-070 · saved articles, repos and advisories — stored locally">
      <form
        role="search"
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setQ(draft);
        }}
      >
        <label htmlFor={`${id}-q`} className="sr-only">
          Search bookmarks
        </label>
        <Input
          id={`${id}-q`}
          value={draft}
          maxLength={200}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Search bookmarks"
        />
        <Button type="submit">
          <Search /> Search
        </Button>
      </form>
      <FilteredItems
        query={items}
        empty={
          <StatePanel
            icon={<Bookmark />}
            title={q ? "No bookmarks match" : "Bookmark articles from the Tech Intel feed"}
            description="“Save to knowledge” indexes an item so JARVIS can cite it in answers."
          />
        }
      />
    </Page>
  );
}
