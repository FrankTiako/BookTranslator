"""L'étagère : une tranche par chapitre, qui se remplit à mesure de la traduction."""
import tkinter as tk
from .theme import BG, ORANGE, PEACH, LINE


class Shelf(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, height=190, bg=BG, highlightthickness=0)
        self.chapters = []
        self.bind("<Configure>", lambda _: self.draw())

    def show(self, chapters):
        """chapters : liste de (caractères, part traduite entre 0 et 1)."""
        self.chapters = chapters
        self.draw()

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        base = h - 8
        self.create_line(0, base + 2, w, base + 2, fill=LINE, width=2)
        items = self.chapters or [(n, 0) for n in (5, 9, 4, 12, 7, 6, 10, 3, 8, 11, 5, 9)]
        weights = [max(n, 1) ** 0.5 for n, _ in items]
        gap = 3 if len(items) < 80 else 1
        unit = max(w - gap * len(items), len(items)) / sum(weights)
        unit = min(unit, 6 if not self.chapters else 40 / max(weights))
        x = 0
        for i, ((_, done), weight) in enumerate(zip(items, weights)):
            width = max(weight * unit, 1)
            top = base - (h - 20) * (0.72 + 0.28 * ((i * 37) % 11) / 10)
            self.create_rectangle(x, top, x + width, base, fill="#1A1A1A", width=0)
            if done:
                level = base - (base - top) * done
                self.create_rectangle(x, level, x + width, base,
                                      fill=ORANGE if done < 1 else "#C85A10", width=0)
                if done < 1:
                    self.create_rectangle(x, level, x + width, level + 2, fill=PEACH, width=0)
            x += width + gap
