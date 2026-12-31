"""Content-sized, non-blocking keyboard reference."""
from . import ui_standard as ui
from .resources import resource_path
import tkinter as tk
from tkinter import font, ttk
from .theme import PANEL as PANEL_BG, BG_SOFT as SECONDARY_BG, TEXT, GOLD_LIGHT, BORDER


def _guide_scrollbar(parent, command):
    bar = ttk.Scrollbar(parent, orient='vertical', command=command)
    style = ttk.Style(parent)
    # Windows visual styles paint their own arrows and ignore arrowcolor.
    # Substitute only those two elements, keeping the native trough and thumb.
    if style.theme_use() in ('vista', 'xpnative', 'winnative'):
        width = bar.winfo_reqwidth()
        # Tk rounds clam arrow boxes to odd pixels and alt boxes to even
        # pixels. Match Windows exactly, including 26 px at 150% scaling.
        source = 'clam' if width % 2 else 'alt'
        name = 'Guide' + source + '.Vertical.TScrollbar'
        layout = style.layout('Vertical.TScrollbar')
        for children in (options.get('children', []) for _, options in layout):
            for i, (element, options) in enumerate(children):
                if element.endswith(('.uparrow', '.downarrow')):
                    key = 'Guide' + source + '.' + element
                    if key not in style.element_names():
                        style.element_create(key, 'from', source, element)
                    children[i] = (key, options)
        style.layout(name, layout)
        style.configure(name, arrowsize=width)
        bar.configure(style=name)
    return bar


class GuidePanels(tk.Frame):
    def __init__(self, parent, groups):
        super().__init__(parent, bg=PANEL_BG)
        self.canvas = tk.Canvas(self, bg=PANEL_BG, highlightthickness=0, width=1, height=1)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.scrollbar = _guide_scrollbar(self, self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.body = tk.Frame(self.canvas, bg=PANEL_BG)
        self.window_item = self.canvas.create_window(0, 0, anchor='nw', window=self.body)
        tk_scale = self.winfo_fpixels('1i') / 96
        self.scale = tk_scale
        self.text_font = font.nametofont('TkDefaultFont')
        # Tk can retain the startup DPI while the owner follows its Windows monitor.
        # Scale only the guide, never the global font or the Tk interpreter.
        if self.tk.call('tk', 'windowingsystem') == 'win32':
            owner_scale = getattr(parent.master, '_get_window_scaling', None)
            if owner_scale is not None:
                self.scale = owner_scale()
        self.adjust_font = abs(self.scale - tk_scale) > 0.01
        if self.adjust_font:
            self.text_font = self.text_font.copy()
            size = int(self.text_font.cget('size'))
            pixels = size * 96 / 72 if size > 0 else -size / tk_scale
            self.text_font.configure(size=-self.px(pixels))
        self.bold = self.text_font.copy()
        self.bold.configure(weight='bold')
        self.unit = self.bold.measure('0')
        self.row_height = self.px(30)
        row_padding = max(self.px(ui.GAP_LABEL), (self.row_height - self.bold.metrics('linespace')) // 2)
        self.panels = []
        self.headings = []
        self.rows = []
        self.key_texts = []
        self.columns = 0
        self.pending_scroll = None
        for sections in groups:
            panel = tk.Frame(self.body, bg=SECONDARY_BG, padx=self.px(ui.INSET), pady=self.px(ui.HALF_CONTROL))
            panel.columnconfigure(1, weight=1)
            self.panels.append(panel)
            row = 0
            for heading, entries in sections:
                if row:
                    tk.Frame(panel, bg=BORDER, height=1).grid(row=row, column=0, columnspan=2,
                                                               sticky='ew', pady=(self.px(ui.GAP_CONTROL), self.px(ui.GAP_CONTROL) - 1))
                    row += 1
                panel.rowconfigure(row, minsize=self.px(28) + self.px(ui.GAP_LABEL))
                title = tk.Label(panel, bg=SECONDARY_BG, fg=TEXT, font=self.bold, padx=0, pady=0, anchor='w', justify='left')
                title.grid(row=row, column=0, columnspan=2, sticky='w', pady=(0, self.px(ui.GAP_LABEL)))
                title.configure(text=heading, anchor='w', justify='left')
                self.headings.append(title)
                row += 1
                for key, action in entries:
                    panel.rowconfigure(row, minsize=self.row_height)
                    shortcut = tk.Label(panel, bg=SECONDARY_BG, fg=GOLD_LIGHT, font=self.bold, justify='right',
                                        padx=0, pady=0, borderwidth=0, highlightthickness=0)
                    shortcut.grid(row=row, column=0, sticky='ne', padx=(0, self.px(ui.GAP_CONTROL)), pady=row_padding)
                    description = tk.Label(panel, bg=SECONDARY_BG, fg=TEXT, font=self.text_font, justify='left',
                                           padx=0, pady=0, borderwidth=0, highlightthickness=0)
                    description.grid(row=row, column=1, sticky='nw', padx=(self.px(ui.GAP_CONTROL), 0), pady=row_padding)
                    shortcut.configure(text=key)
                    description.configure(text=action)
                    self.rows.append((shortcut, description))
                    self.key_texts.append(key)
                    row += 1
        # A withdrawn Windows toplevel can send its provisional width before
        # the requested geometry. Do not measure wrapped rows at that width.
        self.opening = True
        self.bind('<Configure>', self._resize)
        self.body.bind('<Configure>', self.schedule_scroll)
        parent.bind('<MouseWheel>', self.scroll)
        parent.bind('<Button-4>', lambda event: self.scroll(event, -1))
        parent.bind('<Button-5>', lambda event: self.scroll(event, 1))

    def _resize(self, event):
        if not self.opening:
            # Measure at the full viewport first, including after widening a
            # previously scrollable guide. The bar must not cause its own overflow.
            self.arrange(event.width, event.width)

    def px(self, logical):
        return round(logical * self.scale)

    def arrange(self, canvas_width, viewport_width):
        # Use the full viewport to keep the breakpoint stable when the scrollbar appears.
        columns = 2 if len(self.panels) > 1 and viewport_width >= max(self.px(820), 84 * self.unit) else 1
        if self.columns != columns:
            self.columns = columns
            for index, panel in enumerate(self.panels):
                panel.grid(row=index // columns, column=index % columns, sticky='nsew',
                           padx=((self.px(ui.HALF_CONTROL), 0) if index else (0, self.px(ui.HALF_CONTROL))) if columns == 2 else 0,
                           pady=(self.px(ui.GAP_CONTROL) if index and columns == 1 else 0, 0))
            for col in range(2):
                self.body.columnconfigure(col, weight=int(col < columns),
                                          uniform='guide' if col < columns else '')
        width = max(60, (canvas_width - 2 * self.px(ui.HALF_CONTROL) * (columns - 1)) // columns
                    - 2 * self.px(ui.INSET))
        available = width - 2 * self.px(ui.GAP_CONTROL) - 2
        for heading in self.headings:
            heading.configure(wraplength=width)
        for panel in self.panels:
            rows = [(key, action, text) for (key, action), text in zip(self.rows, self.key_texts)
                    if key.master is panel]
            limit = max(self.unit * 6, available - self.unit * 12)
            rendered = [self.shortcut_lines(text, limit) for _, _, text in rows]
            keys = max((self.bold.measure(line) for text in rendered for line in text.splitlines()), default=0)
            keys = min(keys, limit)
            for (key, action, _), display in zip(rows, rendered):
                key.configure(text=display, wraplength=limit)
                room = max(30, available - keys)
                action.configure(wraplength=0 if self.text_font.measure(action.cget('text')) <= room else room)
        self.canvas.itemconfigure(self.window_item, width=canvas_width)
        self.schedule_scroll()

    def shortcut_lines(self, text, limit):
        if self.bold.measure(text) <= limit:
            return text
        # Prefer whole alternatives, keeping names such as "Bild ab" intact.
        groups = text.split(' · ')
        lines = []
        for index, group in enumerate(groups):
            suffix = ' ·' if index + 1 < len(groups) else ''
            if self.bold.measure(group + suffix) <= limit:
                lines.append(group + suffix)
            else:
                lines.append(' /\n'.join(group.split(' / ')) + suffix)
        return '\n'.join(lines)

    def preferred_width(self):
        longest = 0
        for panel in self.panels:
            rows = [(self.bold.measure(text), self.text_font.measure(action.cget('text')))
                    for (key, action), text in zip(self.rows, self.key_texts) if key.master is panel]
            keys = max((key for key, _ in rows), default=0)
            actions = max((action for _, action in rows), default=0)
            # Long explanatory paragraphs can wrap. Short commands should fit on one line.
            longest = max(longest, keys + min(actions, self.px(420)))
        panel_width = longest + 2 * (self.px(ui.INSET) + self.px(ui.GAP_CONTROL)) + self.px(ui.GAP_CONTROL)
        return (len(self.panels) * panel_width + (len(self.panels) - 1) * 2 * self.px(ui.HALF_CONTROL)
                + 2 * self.px(ui.INSET))

    def schedule_scroll(self, _event=None):
        if self.pending_scroll is None:
            self.pending_scroll = self.after_idle(self.update_scroll)

    def update_scroll(self):
        self.pending_scroll = None
        # A withdrawn canvas initially measures 1x1. Showing the scrollbar
        # then can wrap a second line which keeps the scrollbar visible.
        if self.opening or self.winfo_height() <= 1:
            return
        needed = self.body.winfo_reqheight() > self.winfo_height()
        reserve = self.scrollbar.winfo_reqwidth() if needed else 0
        if needed and not self.scrollbar.winfo_manager():
            self.scrollbar.place(relx=1, y=0, anchor='ne', relheight=1)
        elif not needed and self.scrollbar.winfo_manager():
            self.scrollbar.place_forget()
            self.canvas.yview_moveto(0)
        self.canvas.place_configure(width=-reserve)
        width = max(1, self.winfo_width() - reserve)
        if int(float(self.canvas.itemcget(self.window_item, 'width'))) != width:
            self.arrange(width, self.winfo_width())
        self.canvas.configure(scrollregion=self.canvas.bbox(self.window_item))

    def destroy(self):
        if self.pending_scroll is not None:
            self.after_cancel(self.pending_scroll)
        super().destroy()

    def scroll(self, event, steps=None):
        if not self.scrollbar.winfo_ismapped():
            return
        if steps is None:
            steps = (event.delta < 0) - (event.delta > 0)
        self.canvas.yview_scroll(steps, 'units')
        return 'break'



def show_guide(parent, title, groups):
    current = getattr(parent, 'controls_guide', None)
    if current is not None and current.winfo_exists():
        current.destroy()
        return 'break'
    dialog = tk.Toplevel(parent, bg=PANEL_BG)
    dialog.withdraw()
    dialog.attributes('-alpha', 0)
    dialog.transient(parent)
    if dialog.tk.call('tk', 'windowingsystem') == 'win32':
        dialog.iconbitmap(str(resource_path('assets/Freeda.ico')))
    dialog.title(title)
    heading_font = font.nametofont('TkDefaultFont').copy()
    heading_font.configure(size=17, weight='bold')
    dialog.heading_font = heading_font
    heading = tk.Label(dialog, text=title, bg=PANEL_BG, fg=GOLD_LIGHT, font=heading_font)
    panels = GuidePanels(dialog, groups)
    if panels.adjust_font:
        heading_font.configure(size=-panels.px(17 * 96 / 72))
    px = panels.px
    inset = px(ui.INSET)
    heading.pack(anchor='w', padx=inset, pady=(inset, px(ui.GAP_CONTROL)))
    panels.pack(fill='both', expand=True, padx=inset, pady=(0, inset))
    dialog.panels = panels
    max_width = max(200, dialog.winfo_screenwidth() - px(48))
    max_height = max(150, dialog.winfo_screenheight() - px(88))
    width = min(max_width, max(px(400), panels.preferred_width()))
    view = width - 2 * inset
    panels.arrange(view, view)
    dialog.update_idletasks()
    height = min(max_height, panels.body.winfo_reqheight() + heading.winfo_reqheight()
                 + 2 * inset + px(ui.GAP_CONTROL) + px(ui.GAP_LABEL))
    x = max(0, min(dialog.winfo_screenwidth() - width, parent.winfo_rootx() + (parent.winfo_width() - width) // 2))
    y = max(0, min(dialog.winfo_screenheight() - height - px(48), parent.winfo_rooty() + (parent.winfo_height() - height) // 2))
    dialog.geometry(f'{width}x{height}+{x}+{y}')
    dialog.minsize(min(340, width), min(170, height))
    def close(_event=None):
        dialog.destroy()
        return 'break'
    dialog.bind('<Escape>', close)
    dialog.bind('<F1>', close)
    # Geometry and scrollbar decisions need the mapped canvas dimensions.
    # Keep the native window transparent until both are settled.
    dialog.deiconify()
    dialog.update_idletasks()
    panels.arrange(panels.winfo_width(), panels.winfo_width())
    dialog.update_idletasks()
    panels.opening = False
    panels.update_scroll()
    dialog.update_idletasks()
    dialog.attributes('-alpha', 1)
    dialog.focus_set()
    parent.controls_guide = dialog
    return 'break'
