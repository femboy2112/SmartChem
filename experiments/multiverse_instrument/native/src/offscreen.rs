use crate::{Action, Instrument};
use gibson_world_desktop::gibson::ui::native::{NativeFrameId, NativeHitMap};
use gibson_world_desktop::gibson::ui::{skins, UiEnvironment, UiRuntime};
use gibson_world_desktop::software::{Framebuffer, SoftwareRenderer};
use gibson_world_desktop::DesktopWorld;
use std::error::Error;
use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::Path;
use std::time::Duration;

#[derive(Clone, Copy)]
pub struct Size {
    width: u32,
    height: u32,
    scale: f64,
    wide: bool,
}

impl Size {
    pub const WIDE: Self = Self {
        width: 1160,
        height: 700,
        scale: 1.0,
        wide: true,
    };
    pub const NARROW: Self = Self {
        width: 530,
        height: 900,
        scale: 1.0,
        wide: false,
    };
}

fn render(
    runtime: &mut UiRuntime<Action>,
    renderer: &mut SoftwareRenderer,
    instrument: &Instrument,
    size: Size,
    revision: u64,
) -> Result<(Vec<u32>, NativeHitMap), Box<dyn Error>> {
    let tree = instrument.tree(size.wide);
    let scene = runtime.native_frame(
        &tree,
        UiEnvironment::default(),
        Duration::ZERO,
        NativeFrameId { view: 1, revision },
    )?;
    let mut pixels = vec![0; (size.width * size.height) as usize];
    let hit_map = renderer.render(
        Framebuffer {
            pixels: &mut pixels,
            width: size.width,
            height: size.height,
            scale: size.scale,
        },
        &scene,
        scene.focus.as_ref(),
        instrument.palette(),
    )?;
    Ok((pixels, hit_map))
}

pub fn write(instrument: &Instrument, path: &Path, size: Size) -> Result<(), Box<dyn Error>> {
    let (pixels, _) = render(
        &mut UiRuntime::new(skins::SWISS_SIGNAL),
        &mut SoftwareRenderer::default(),
        instrument,
        size,
        1,
    )?;
    let mut output = BufWriter::new(File::create(path)?);
    write!(output, "P6\n{} {}\n255\n", size.width, size.height)?;
    for rgb in pixels {
        output.write_all(&rgb.to_be_bytes()[1..])?;
    }
    output.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::record::{Channel, Record};
    use gibson_world_desktop::gibson::ui::Key;

    fn hit(map: &NativeHitMap, size: Size, key: &str) -> (i32, i32) {
        let key = Key::named(key);
        for y in (0..(f64::from(size.height) / size.scale) as i32).step_by(4) {
            for x in (0..(f64::from(size.width) / size.scale) as i32).step_by(4) {
                if map.target_at(x, y) == Some(&key) {
                    return (x, y);
                }
            }
        }
        panic!("target has no painted hit: {key}");
    }

    #[test]
    fn renders_and_routes_arbitrary_keys_across_reorder_modal_and_dpi() {
        let mut instrument = Instrument::new(Record::load().unwrap());
        let mut runtime = UiRuntime::new(skins::SWISS_SIGNAL);
        let mut renderer = SoftwareRenderer::default();
        let (wide, map) = render(&mut runtime, &mut renderer, &instrument, Size::WIDE, 1).unwrap();
        let field_wide = hit(&map, Size::WIDE, "thermal-grid/1/1");
        let ledger_wide = hit(&map, Size::WIDE, "origin/bath-west");
        assert!(field_wide.0 < ledger_wide.0);

        let (repeated, _) =
            render(&mut runtime, &mut renderer, &instrument, Size::WIDE, 2).unwrap();
        assert_eq!(wide, repeated);
        assert!(runtime
            .activate_native(&map, field_wide.0, field_wide.1)
            .actions
            .is_empty());

        let (narrow, map) =
            render(&mut runtime, &mut renderer, &instrument, Size::NARROW, 3).unwrap();
        let field_narrow = hit(&map, Size::NARROW, "thermal-grid/1/1");
        let ledger_narrow = hit(&map, Size::NARROW, "origin/bath-west");
        assert!(ledger_narrow.1 < field_narrow.1);
        assert_ne!(wide, narrow);
        for action in runtime
            .activate_native(&map, ledger_narrow.0, ledger_narrow.1)
            .actions
        {
            instrument.apply(action);
        }
        assert_eq!(instrument.channel, Channel::WestBath);

        let scaled = Size {
            width: 1060,
            height: 1800,
            scale: 2.0,
            ..Size::NARROW
        };
        let (_, map) = render(&mut runtime, &mut renderer, &instrument, scaled, 4).unwrap();
        assert_eq!(hit(&map, scaled, "thermal-grid/1/1"), field_narrow);
        let (x, y) = hit(&map, scaled, "worker-receipt");
        let action = runtime.activate_native(&map, x, y).actions.pop().unwrap();
        instrument.apply(action);
        assert!(instrument.provenance_open);
        let (_, map) = render(&mut runtime, &mut renderer, &instrument, scaled, 5).unwrap();
        assert!(runtime
            .activate_native(&map, ledger_narrow.0, ledger_narrow.1)
            .actions
            .is_empty());
        let (x, y) = hit(&map, scaled, "source-inspector/close");
        let action = runtime.activate_native(&map, x, y).actions.pop().unwrap();
        instrument.apply(action);
        assert!(!instrument.provenance_open);
    }
}
