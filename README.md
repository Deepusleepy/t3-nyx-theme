# Nyx

A pixel sky for [T3 Code](https://t3.codes), day and night. In light mode, a lavender aurora rises above banks of clouds with gold edges. Dark mode keeps the original starry sky. The composer and menus use tinted gradients over a solid base so scrolling text stays hidden.

![Nyx in light mode](previews/nyx-day.png)

The older screenshots below show the previous live blur. [Compare the current glass settings](#glass-opacity).

![New thread](previews/new-thread.png)
![A conversation](previews/thread.png)

<details>
<summary>More screenshots</summary>

![Model picker](previews/model-picker.png)
![Side panel](previews/side-panel.png)
![Pull requests](previews/pull-requests.png)
![Usage](previews/usage.png)
![Settings](previews/settings.png)

</details>

## Nyx and Nyx Plus

The three themes are Nyx, Nyx Plus, and the seasonal Nyxmas. You can install any of them and switch between them in the T3 theme picker.

- **Nyx** changes only colors and the background.
- **Nyx Plus** uses the same sky and adds two layout changes.
  - **Title-first sidebar rows.** Each row shows the thread title first, then the project and status, then the row's other details, such as the computer or branch. Pinned and draft markers sit before the title.
  - **Compact model picker.** Search sits on top, followed by provider icons, the model list, and sliding glass keys for effort. Effort keys hide for models that do not use them. Fast is a single on/off key, and favorite stars glow lavender. The add provider button sits at the end of the provider row.

![Nyx Plus sidebar](previews/plus-sidebar.png)
![Nyx Plus model picker](previews/plus-model-picker.png)

## Nyxmas

A Christmas version of Nyx. It follows your light or dark setting. The light half is a snowy morning, as if the night sky has turned to day. The dark half is Christmas Eve, with the original Nyx aurora over snowy hills. Both halves keep the aurora and LED dots, and both have the same easter eggs.

- Gold stars, snowflakes, pine trees with lights, and presents in the snow.
- Twinkling lights along the top of every chat.
- A Santa hat on the T3 logo. Hover over the new thread heading and the hat wiggles.
- A sleigh pulled by two galloping reindeer flies across the new thread screen every 32 seconds.
- Falling snow on the new thread screen.
- The send button is a hanging ornament that swings when you hover over it.
- Snow on top of the composer, your messages, the thread details card, and the Settings window.
- Candy cane stripes on the selected thread, scrollbars, switches, usage bars, and the context meter.
- CPU, memory, and disk meters fade from holly green to gold to red as they fill.
- An aurora glow and LED dots behind both terminals.
- A snowman at the end of the sidebar footer. Hover over the footer and it hops. The update button sits with the other footer buttons so the snowman never covers it.

All motion stops when **Reduce motion** is on in your system settings.

![Nyxmas light, new thread](previews/nyxmas-new-thread.png)
![Nyxmas light, thread](previews/nyxmas-thread.png)
![Nyxmas dark, new thread](previews/nyxmas-eve-new-thread.png)
![Nyxmas dark, thread](previews/nyxmas-eve-thread.png)

## Install

Each file includes both appearances. Download the theme file and apply it with the `t3` CLI.

Install Nyx:

```sh
curl -fsSL https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyx.json -o nyx.json
t3 theme set nyx.json
```

Install Nyx Plus:

```sh
curl -fsSL https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyx-plus.json -o nyx-plus.json
t3 theme set nyx-plus.json
```

Install Nyxmas, light and dark together:

```sh
curl -fsSL https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyxmas.json -o nyxmas.json
t3 theme set nyxmas.json
```

T3 applies the theme right away in both the desktop app and the browser. If you install more than one, the last one you set becomes active. To go back to the default theme, pick another theme in the theme picker or run `t3 theme set t3-chat`.

### Install with an agent

Paste this into a T3 Code thread:

> Install a theme from https://github.com/Deepusleepy/t3-nyx-theme. Follow the "Instructions for agents" section of its README.

Your agent will ask whether you want Nyx, Nyx Plus, Nyxmas, or more than one. Name your choice in the message to skip the question.

### Instructions for agents

1. This repo has three themes. **Nyx** changes only colors and the background. **Nyx Plus** keeps the same sky and adds title-first sidebar rows and a compact model picker. **Nyxmas** is a Christmas version of Nyx with snow, lights, and animated easter eggs. Each theme file holds both its light and dark appearances. They can be installed side by side.
2. Unless the user already named "Nyx Plus", "plain Nyx", "Nyxmas", or several of them, ask which they want. Saying "the Nyx theme" alone is not a choice, so ask. If they want more than one, ask which one to make active now.
3. Download each chosen file from `https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyx.json`, `https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyx-plus.json`, and `https://raw.githubusercontent.com/Deepusleepy/t3-nyx-theme/main/nyxmas.json`.
4. If the `t3` command is available, run `t3 theme set <path>` for each file. Otherwise call the `t3_theme_set` tool with `themeId` set to `"nyx"`, `"nyx-plus"`, or `"nyxmas"` and the file JSON as `theme`.
5. Each install switches T3 to that theme, so install the theme the user wants active last.
6. Do not edit the JSON files. They are generated by `build.py`.

## Requirements

- T3 Code Nightly 0.1.18 from December 20, 2026 or later. Earlier versions reject the themes because their CSS is over the old size limit.
- Desktop app or browser. The phone app does not use themes.

## Notes

- All three themes include light and dark modes. Choose **Light**, **Dark** or **System** under **Settings > Appearance**. If you previously installed a dark-only version, reinstall your theme to get the daylight sky.
- The sky background scales to any window size.
- If a future T3 update changes its layout, affected touches fall back to T3's default look without breaking the app.

### Glass opacity

In **Settings > Appearance**, lower **Glass opacity** for a stronger lavender tint or raise it for the base theme color. The composer, menus and standard dialogs stay opaque to prevent flicker. The sidebar still uses a pre-blurred sky, and Settings keeps its sky artwork.

| Nyx side chat at 40% | Nyx side chat at 100% |
| --- | --- |
| ![Stronger lavender tint](previews/glass-40.png) | ![Base theme color](previews/glass-100.png) |

## Build it yourself

`glass.css` supplies static glass surfaces for all themes. `theme.css` holds the shared Nyx styles, `day.css` supplies the light palette, `plus.css` adds the Nyx Plus layout, and `art.py` generates both skies. `xmas.css` holds the shared Christmas easter eggs, `nyxmas.css` and `eve.css` hold the light and dark surfaces, and `xmas_art.py` paints both skies. `xmas_art.py` also draws the hat, snowman, sleigh, lights, and snow caps into a hidden strip above the sky, so both halves share one set of sprites. `build.py` bundles everything into `nyx.json`, `nyx-plus.json`, and `nyxmas.json`.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
```

### Test glass surfaces, the sidebar and pinned cells

With Google Chrome installed, run the visual regression tests after building the themes.

```sh
.venv/bin/pip install playwright
.venv/bin/python -m unittest discover -s tests
```

## License

[MIT](LICENSE)
