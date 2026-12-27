import customtkinter as ctk

BG, PANEL, ORANGE, PEACH, WHITE = "#090909", "#1A1A1A", "#F97316", "#FDBA74", "#FFFFFF"
LINE, MUTED = "#2A2A2A", "#9A9A9A"


def font(size=13, weight="normal", family="Segoe UI"):
    return ctk.CTkFont(family=family, size=size, weight=weight)


def title(parent, text, size=20):
    return ctk.CTkLabel(parent, text=text, text_color=WHITE, font=font(size, family="Georgia"), anchor="w")


def label(parent, text, color=MUTED, size=12):
    return ctk.CTkLabel(parent, text=text, text_color=color, font=font(size), anchor="w", justify="left")


def button(parent, text, command, primary=False, **kw):
    colors = (dict(fg_color=ORANGE, hover_color=PEACH, text_color=BG, font=font(13, "bold")) if primary else
              dict(fg_color=PANEL, hover_color=LINE, text_color=PEACH, border_width=1,
                   border_color=LINE, font=font(13)))
    return ctk.CTkButton(parent, text=text, command=command, height=36, corner_radius=8, **(colors | kw))


def entry(parent, var, **kw):
    return ctk.CTkEntry(parent, textvariable=var, height=34, fg_color=BG, border_color=LINE,
                        text_color=WHITE, **kw)


def combo(parent, var, values, **kw):
    return ctk.CTkComboBox(parent, variable=var, values=values, height=34, fg_color=BG, border_color=LINE,
                           button_color=LINE, button_hover_color=ORANGE, dropdown_fg_color=PANEL,
                           dropdown_hover_color=LINE, text_color=WHITE, **kw)


def textbox(parent, height):
    return ctk.CTkTextbox(parent, height=height, fg_color=BG, border_color=LINE, border_width=1,
                          text_color=WHITE, wrap="word", font=font(12))
