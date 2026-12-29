mod graphics;
#[cfg(feature = "software")]
mod offscreen;
mod record;

use gibson_world_desktop::gibson::input::{Event, KeyCode};
use gibson_world_desktop::gibson::raster::RgbaRaster;
use gibson_world_desktop::gibson::ui::{
    button, column, heading, label, modal, panel, pixel_image, row, screen, skins, status, text,
    App, AppEvent, Control, Density, Element, MotionPreference, Skin,
};
use gibson_world_desktop::DesktopWorld;
use graphics::{temperature_grid, temperature_range, transfer_history};
use record::{Channel, Record, Sample, State, CELLS, COLUMNS, ROWS, SAMPLES};
use std::error::Error;
use std::ops::Range;
use std::sync::Arc;

#[derive(Clone)]
enum Action {
    Previous,
    Next,
    SelectCell(usize),
    SelectChannel(Channel),
    ToggleHistoryZoom,
    ShowProvenance,
    CloseProvenance,
}

struct Instrument {
    record: Record,
    heatmaps: [Arc<RgbaRaster>; SAMPLES],
    temperature_range: (f64, f64),
    history: (Arc<RgbaRaster>, f64),
    sample: usize,
    cell: usize,
    channel: Channel,
    zoomed: bool,
    provenance_open: bool,
}

impl Instrument {
    fn new(record: Record) -> Self {
        let temperature_range = temperature_range(&record);
        let heatmaps = record
            .frames
            .each_ref()
            .map(|frame| Arc::new(temperature_grid(frame, temperature_range)));
        let channel = Channel::Valve;
        let (history, limit) = transfer_history(&record, channel, 0..SAMPLES);
        Self {
            record,
            heatmaps,
            temperature_range,
            history: (Arc::new(history), limit),
            sample: 0,
            cell: 0,
            channel,
            zoomed: false,
            provenance_open: false,
        }
    }

    fn current(&self) -> &Sample {
        &self.record.frames[self.sample]
    }

    fn history_window(&self) -> Range<usize> {
        const ZOOM_SAMPLES: usize = 5;
        if self.zoomed {
            let start = self
                .sample
                .saturating_sub(ZOOM_SAMPLES / 2)
                .min(SAMPLES - ZOOM_SAMPLES);
            start..start + ZOOM_SAMPLES
        } else {
            0..SAMPLES
        }
    }

    fn refresh_history(&mut self) {
        let (raster, limit) = transfer_history(&self.record, self.channel, self.history_window());
        self.history = (Arc::new(raster), limit);
    }

    fn timeline(&self) -> Element<Action> {
        let sample = self.current();
        column()
            .child(label(format!(
                "Sample {}/{}   ·   {:.2} s   ·   Stage {} {:?}",
                self.sample + 1,
                SAMPLES,
                sample.time_s,
                sample.stage + 1,
                sample.side
            )))
            .child(
                row()
                    .gap(1)
                    .child(
                        button("Previous")
                            .key("travel.backward")
                            .disabled(self.sample == 0)
                            .on_press(Action::Previous),
                    )
                    .child(
                        button("Next")
                            .key("travel.forward")
                            .disabled(self.sample + 1 == SAMPLES)
                            .on_press(Action::Next),
                    )
                    .child(
                        button("Provenance")
                            .key("worker-receipt")
                            .on_press(Action::ShowProvenance),
                    ),
            )
    }

    fn field(&self) -> Element<Action> {
        let (low, high) = self.temperature_range;
        let sample = self.current();
        panel("Temperature field")
            .child(pixel_image(
                Arc::clone(&self.heatmaps[self.sample]),
                (32, 6),
            ))
            .child(text(format!("Blue {low:.2} K   ·   Amber {high:.2} K")))
            .children((0..ROWS).map(|index| {
                row().gap(1).children((0..COLUMNS).map(|column| {
                    let cell = index * COLUMNS + column;
                    button(format!("Cell {cell}"))
                        .key(format!("thermal-grid/{index}/{column}"))
                        .selected(self.cell == cell)
                        .on_press(Action::SelectCell(cell))
                }))
            }))
            .child(label(format!(
                "Cell {}   ·   {:.3} K",
                self.cell, sample.temperature_k[self.cell]
            )))
    }

    fn ledger(&self) -> Element<Action> {
        let sample = self.current();
        let reading = sample.reading(self.channel);
        let transfer = match (reading.transfer_j, reading.state) {
            (Some(value), _) => format!("{value:+.3} J over {:.2} s", sample.interval_s),
            (None, State::Inactive) => "J unavailable: bath inactive".into(),
            (None, _) => "J unavailable: no elapsed interval".into(),
        };
        let power = reading
            .power_w
            .map_or("W unavailable: bath inactive".into(), |value| {
                format!("{value:+.3} W instantaneous")
            });

        let window = self.history_window();
        panel("Signed transfer ledger")
            .child(row().gap(1).children(Channel::ALL.map(|channel| {
                button(channel.label())
                    .key(channel.key())
                    .selected(self.channel == channel)
                    .on_press(Action::SelectChannel(channel))
            })))
            .child(label(reading.state.label()))
            .child(label(transfer))
            .child(label(power))
            .child(pixel_image(Arc::clone(&self.history.0), (37, 4)))
            .child(text(format!(
                "Scale ±{:.2} J · Samples {}–{}",
                self.history.1,
                window.start + 1,
                window.end
            )))
            .child(text(self.channel.sign_convention()))
            .child(
                button(if self.zoomed {
                    "Show all samples"
                } else {
                    "Zoom to sample"
                })
                .key("window-of-observations")
                .on_press(Action::ToggleHistoryZoom),
            )
    }

    fn provenance(&self) -> Element<Action> {
        let source = &self.record.provenance;
        let fields = [
            ("Worker revision", &source.source_revision),
            ("Source SHA-256", &source.source_sha256),
            ("Input spec SHA-256", &source.spec_sha256),
            ("Model SHA-256", &source.model_sha256),
            ("Record SHA-256", &source.record_sha256),
            ("Artifact SHA-256", &source.artifact_sha256),
        ];
        modal("Synthetic worker provenance")
            .gap(0)
            .key("source-inspector/overlay")
            .on_dismiss(Action::CloseProvenance)
            .children(fields.map(|(name, value)| {
                let (first, rest) =
                    value.split_at(if value.len() <= 40 { value.len() } else { 32 });
                let body = column().gap(0).child(label(name)).child(label(first));
                if rest.is_empty() {
                    body
                } else {
                    body.child(label(rest))
                }
            }))
            .child(
                button("Close")
                    .key("source-inspector/close")
                    .on_press(Action::CloseProvenance),
            )
    }

    fn receipt(&self) -> String {
        let sample = self.current();
        let reading = sample.reading(self.channel);
        format!(
            "thermal sample={} side={:?} t_s={:.2} cell={} K={:.6} channel={} state={:?} J={:?} W={:?} zoomed={} provenance_open={}",
            self.sample,
            sample.side,
            sample.time_s,
            self.cell,
            sample.temperature_k[self.cell],
            self.channel.key(),
            reading.state,
            reading.transfer_j,
            reading.power_w,
            self.zoomed,
            self.provenance_open,
        )
    }
}

impl DesktopWorld for Instrument {
    type Action = Action;

    fn title(&self) -> &str {
        "SmartChem Heat Ledger"
    }

    #[cfg(feature = "software")]
    fn palette(&self) -> gibson_world_desktop::software::Palette {
        gibson_world_desktop::software::Palette {
            background: 0x1c1917,
            surface: 0x2a2623,
            border: 0x887460,
            selected: 0x633b24,
            accent: 0xffc78e,
            foreground: 0xfff4e7,
            subdued: 0xd6c7b6,
            ..Default::default()
        }
    }

    fn tree(&self, wide: bool) -> Element<Action> {
        let instruments = if wide {
            row()
                .gap(2)
                .child(self.field().grow(1.0))
                .child(self.ledger().grow(1.0))
        } else {
            column().gap(1).child(self.ledger()).child(self.field())
        };
        let content = screen()
            .padding(1)
            .gap(1)
            .child(heading("Heat ledger"))
            .child(status(
                "Synthetic model · Empirical evidence unverified · Uncertainty unknown",
            ))
            .child(self.timeline())
            .child(instruments);
        if self.provenance_open {
            content.overlay(self.provenance())
        } else {
            content
        }
    }

    fn apply(&mut self, action: Action) -> Control {
        if self.provenance_open {
            if matches!(action, Action::CloseProvenance) {
                self.provenance_open = false;
            }
            return Control::Continue;
        }
        let prior_sample = self.sample;
        let prior_channel = self.channel;
        let prior_zoom = self.zoomed;
        match action {
            Action::Previous => self.sample = self.sample.saturating_sub(1),
            Action::Next => self.sample = (self.sample + 1).min(SAMPLES - 1),
            Action::SelectCell(cell) if cell < CELLS => self.cell = cell,
            Action::SelectChannel(channel) => self.channel = channel,
            Action::ToggleHistoryZoom => self.zoomed = !self.zoomed,
            Action::ShowProvenance => self.provenance_open = true,
            _ => {}
        }
        if self.channel != prior_channel
            || self.zoomed != prior_zoom
            || (self.zoomed && self.sample != prior_sample)
        {
            self.refresh_history();
        }
        Control::Continue
    }
}

fn terminal(instrument: Instrument) -> std::io::Result<Instrument> {
    App::fullscreen()
        .skin(Skin {
            density: Density::Compact,
            ..skins::SWISS_SIGNAL
        })
        .motion(MotionPreference::None)
        .run(
            instrument,
            |instrument, event| match event {
                AppEvent::Action(action) => instrument.apply(action),
                AppEvent::Input(Event::Key(key)) if key.code == KeyCode::Esc => {
                    if instrument.provenance_open {
                        instrument.apply(Action::CloseProvenance)
                    } else {
                        Control::Quit
                    }
                }
                _ => Control::Continue,
            },
            |instrument, cx| instrument.tree(cx.environment.width >= 76),
        )
}

fn main() -> Result<(), Box<dyn Error>> {
    let instrument = Instrument::new(Record::load()?);
    let mut args = std::env::args().skip(1);
    let instrument = match args.next().as_deref() {
        Some("--terminal") => terminal(instrument)?,
        #[cfg(all(feature = "x11", target_os = "linux"))]
        Some("--native") => gibson_world_desktop::run(instrument)?,
        #[cfg(feature = "software")]
        Some("--offscreen") => {
            let path = args.next().ok_or("provide a PPM output path")?;
            let size = match args.next().as_deref() {
                None | Some("wide") => offscreen::Size::WIDE,
                Some("narrow") => offscreen::Size::NARROW,
                _ => return Err("offscreen size must be wide or narrow".into()),
            };
            offscreen::write(&instrument, std::path::Path::new(&path), size)?;
            instrument
        }
        _ => {
            return Err(concat!(
                "usage: smartchem-heat-ledger --terminal | --native (Linux X11 feature)",
                " | --offscreen FILE.ppm [wide|narrow] (software feature)"
            )
            .into())
        }
    };
    eprintln!("{}", instrument.receipt());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn navigation_preserves_the_recorded_switch_and_negative_transfer() {
        let mut instrument = Instrument::new(Record::load().unwrap());
        instrument.apply(Action::Previous);
        assert_eq!(instrument.sample, 0);
        for _ in 0..6 {
            instrument.apply(Action::Next);
        }
        instrument.apply(Action::SelectCell(4));
        instrument.apply(Action::SelectChannel(Channel::WestBath));
        instrument.apply(Action::ToggleHistoryZoom);
        assert_eq!(instrument.history_window(), 4..9);
        let receipt = instrument.receipt();
        assert!(receipt.contains("sample=6 side=Sample t_s=1.25 cell=4"));
        assert!(receipt.contains("J=Some(-1.44126252518941)"));
        instrument.apply(Action::Previous);
        let sample = instrument.current();
        assert_eq!(sample.time_s, 1.0);
        assert_eq!(sample.reading(Channel::WestBath).transfer_j, None);
        assert!(sample.reading(Channel::WestBath).power_w.unwrap() < 0.0);
        for _ in 0..SAMPLES {
            instrument.apply(Action::Next);
        }
        assert_eq!(instrument.sample, SAMPLES - 1);
        assert_eq!(instrument.history_window(), 5..10);
    }

    #[test]
    fn modal_blocks_underlay_actions_and_invalid_cell_stays_unselected() {
        let mut instrument = Instrument::new(Record::load().unwrap());
        instrument.apply(Action::ShowProvenance);
        instrument.apply(Action::SelectCell(5));
        instrument.apply(Action::Next);
        assert_eq!((instrument.cell, instrument.sample), (0, 0));
        instrument.apply(Action::CloseProvenance);
        instrument.apply(Action::SelectCell(CELLS));
        assert_eq!(instrument.cell, 0);
        instrument.apply(Action::SelectCell(5));
        assert_eq!(instrument.cell, 5);
    }
}
