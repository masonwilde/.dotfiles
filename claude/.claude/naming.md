# Naming

How names are written in Mason's code, with real renames as the examples. Every pair below was
changed in review on Alku 0.0.3 (2026-12-05), after the left-hand style was defended as "literal"
and ruled wrong. A reviewer's naming finding is taken, not weighed against existing style.

## The rules

1. **A type is a noun that says what the thing is.** Not a past participle, not a verb.
2. **A method that changes its receiver is an imperative verb.** A method that returns a new
   value says what it returns. On a method that returns a new value, a participle followed by a
   preposition is allowed (`steered_toward`, `pivot_settled_toward`), a bare participle is not.
3. **A name is what a Rust or game programmer expects to read.** No English phrase where a
   conventional word exists. No coined word.
4. **Units and frames are in the name.** `_m`, `_s`, `_rad`, `_deg`, `_px`.
5. **One word for one concept**, across code, UI labels, flags and docs.
6. **A name never shadows what it came from**, and never repeats its type or module.
   `Swing::swing_steered_toward` is `Swing::steered_toward`.
7. **A predicate has no side effects.** A function that counts and answers is named for the
   counting.
8. **A constant says what it measures**, not how it looks in a sentence.

## Types: participles and verbs to nouns

| Was | Is | Why |
|---|---|---|
| `MovedBody` | `BodyTick` | it is one tick's result, not a body |
| `SteppedBody` | `ServerBodyState` | says whose state crosses the wire |
| `WalkedBody` | `ServerBody` | the server's record of a body |
| `Predicted` | `OwnBodyPrediction` | a participle alone names nothing |
| `Predicts(pub bool)` | `Prediction { enabled: bool }` | a verb is not a type, and the bool gets a name |
| `Filming` | `FilmProgress` | |
| `BodyMotion` | `BodyState` | holds position, facing and footing, which is state |
| `Turns(Knob)`, `Says(Knob)`, `Marks(Knob)` | `KnobRow`, `KnobValueText`, `KnobTick` | components are things |
| `Keys` | `MoveKeys` | says which keys |
| `SentInputs` | `InputHistory` | it also holds what was never sent |
| `Inputs` | `InputPacket` | |
| `Act` | `FilmStep` | |
| `UnderTheBody` | `GroundInGaitFrame` | a phrase became the thing and its frame |
| `ArrivedOfAnother` | `OtherBodyChanged` | |
| `ABody = Without<ChildOf>` | a `Head` marker, `Without<Head>` | the alias lied: any unparented entity matched |
| `Look` (twice in one crate) | `ViewFrame { forward, right, up }` | two types, one name |
| `Figure` (component) beside `figure::Figure` | `DrawnFigure` | |
| `ShotOutcome` returned by a film | `PictureOutcome` | a name must stay true when the code is shared |
| `BodyInRangeBit` (set means hidden) | `BodyOutOfRangeBit` | the name said the opposite of the bit |
| `SanitizedInput` | `FiniteInput` | nothing is cleaned; say what is guaranteed |
| `Settled`, `AimedForThePicture` | `SettledRun`, `PictureAimSet` | participle and clause types again |
| `Ran { For(Seconds), Over(Metres) }`, `Told<'a>` | `ShapeProgress`, `MotionInput` | a past tense verb names an event, not the value carried |
| `DrawsTheStars` (camera marker), `StarsOnTheGpu` | `StarsCamera`, `StarsGpuBuffers` | a marker is named for what it marks |
| `Fading` (a component on a tile) | `TileFade` | |

## Functions and methods

| Was | Is | Why |
|---|---|---|
| `reconciled(&mut self)` | `reconcile` | mutates, so imperative |
| `stepped(&mut self)` | `step` | |
| `taken(self, ..)` | `take` | |
| `sanitized(input)`, then `sanitize` | `validate` | it refuses, it does not clean |
| `place_the_eye_on_its_boom`, `set_what_each_client_is_sent` | `place_eye_on_boom`, `update_client_interest` | a system is a short imperative verb and its object, no articles |
| `moved(..) -> MovedBody` | `body_tick(..) -> BodyTick` | |
| `posed(figure, tick, ..) -> Pose` | `pose_after` | a noun phrase for what it returns |
| `eased(arrivals, now)` | `interpolated_body` | says what comes back |
| `dragged(from, knob, px)` | `value_after_drag` | |
| `said(knob, settings)` | `value_text` | |
| `drawn()` | `drawn_body()` | |
| `Corrections::count(&mut self, m)` beside field `count` | `record` | |
| `with_the_pivot_settling` | `pivot_settled_toward` | |
| `with_its_length_toward` | `length_eased_toward` | |
| `with_the_rise_stopped_at(most)` | `with_rise_capped_at(max_rise_m)` | |
| `turned_from_the_body(body_was, moves)` | `head::turn_rad(prior_body_facing, is_moving)` | unit, and parameters that say what they are |
| `level_or_any` | `along_ground_or_any` | |
| `write_or_clear_the_panel` | `spawn_or_despawn_panel` | the engine's own verbs |
| `written_at(px)` | `font_of_size` | |
| `hold_on(keyboard)` | `press_on` | |
| `next()` on the input history | `make_next_input` | it numbers and records too |
| `usual()` | `default_value()` | |
| `share_along_its_range` | `fraction_of_range` | |
| `number_in(&mut settings)` | `field_mut` | Rust's convention for a `&mut` accessor |
| `is_starved_after_a_tick_without_input` (counted a tick) | `count_tick_without_input() -> bool` | rule 7 |
| `roof_is_lower_than_the_capsule(capsule, ..)` | `Capsule::fits_under(..)` | a method on the thing, stated positively |
| `Pen::of(..)`, `Stroke::of(..)`, `Ring::of_a_head(..)` | `Pen::new`, `Stroke::new`, `Ring::for_head` | a constructor is `new`, or `for_` what it is made for |
| `dip(inks, pen, told)` | `set_pen_if_changed(inks, ink, pen)` | a metaphor is not a verb; say what is written and when |
| `Angles::turned(joint, way, deg)`, `turned_to(joint, quat)` | `with_turn_added`, `with_joint_turn` | a copy with one thing changed is `with_` that thing |
| `Angles::in_range()` | `clamped_to_limits()` | a phrase where the glam verb exists |
| `Footing::settled(gap) -> (Footing, f32)` | `MidTickFooting::over_gap(gap)` | says what comes back |
| test helpers `on_the_ground()`, `in_the_air()` | `ground_footing()`, `air_footing()` | a helper is named for the value it builds |
| `roof_is_too_low`, `centre_is_wall`, `the_sun_is_up`, a closure `opens_the_menu` | `is_roof_too_low`, `is_centre_wall`, `is_sun_up`, `is_menu_open` | a predicate starts `is_` |
| `up_to_the_horizon() -> Vec4` (up, and the dip's sine in w) | `up_and_horizon_dip` | name both halves of a packed value |
| `Footing::pulled(..) -> MidTickFooting`, `Stance::travelled` | `mid_tick`, `after_travel` | a participle alone does not say what comes back |
| `stopped_rising()`, `lifted(by)`, `moved(by)` | `with_rise_stopped`, `with_lift`, `with_offset` | a copy with one thing changed is `with_` that thing |
| `Feet::planted_from(pose, ..)` | `Feet::from_pose` | a constructor from another value is `from_` |
| shader `through_the_air(direction)` | `air_transmittance` | the quantity the function returns |
| `Swing::carried_by(moved)`, `LeanTravel::carried_by`, `begun_again_toward` | `Swing::after_move`, `LeanTravel::after_move`, `Swing::restarted_toward` | |
| `the_map()`, test helpers `the_disc(app)`, `the_band(app)` | `heavens_map`, `moon_disc_state`, `band_state` | an article is not a name |
| `eye_this_high_at(place, height_m)`, `a_client_id_unlikely_to_clash(now)` | `eye_at_height`, `client_id_for` | a clause on `a` or `this` is still a clause |
| test helpers `coming_in_at(f)`, `world_stepped_past_a_fade(spawn)` | `inward_fade`, `world_after_fade` | |
| `stride_pelvis_height`, `stride_cycle` beside `stroll_ground` (all the walk's) | `walk_pelvis_height`, `walk_cycle`, `walk_ground` | one concept, one word, pairing with `run_ground` |
| `Motion::ran()`, `take_played()` | `shape_progress()`, `take_span()` | a getter is named for the type it returns (`ShapeProgress`, `ShapeSpan`), not the verb that made it |
| `Feet::stand_as(stands: FootPlacement)` | `set_foot_placement(foot_placement)` | |
| `up_and_horizon_dip() -> Vec4` (w is the dip's sine) | `up_and_horizon_dip_sin` | say which quantity, not just which angle |
| `being_written(path) -> PathBuf` | `temporary_path` | a participle is not a path |
| `hips_into(heading) -> f32` (degrees, before easing) | `full_hip_turn_deg` | a clause, and the unit was missing |
| test helpers `a_turned_pelvis()`, `an_awkward_pose()`, private `within_half_a_turn`, `reached_as_a_foot_lands` | `turned_pelvis`, `awkward_pose`, `wrapped_to_half_turn`, `reached_at_walk_touchdown` | no articles in functions either |
| `drawing::drawing_plugin`, `film::film_plugin` (each module's) | `drawing::plugin`, `film::plugin` | the module already says whose plugin it is |
| `ink::embed_ink_shaders` | `ink::embed_shaders` | rule 6: the module is written in front at every call |
| `film::picture_outcome`, `shot::picture_outcome` (were `film_outcome`, `shot_outcome`) | `film::outcome`, `shot::outcome` | a name that repeats its return type `PictureOutcome`; the module says which |

## Fields, locals and parameters

| Was | Is |
|---|---|
| `point_m` (a position) | `position_m` |
| `placed_m` | `position_before_rise_m` |
| `head_turned` | `head_turn_rad` |
| `stood`, `looking` | `start_frame`, `look_frame` |
| `slid_m`, `wished_m` | `slid_position_m`, `wished_displacement_m` |
| `most_rise_m` | `max_rise_m` |
| `share`, `free_share`, `share_settled` | `fraction`, `free_fraction`, `fraction_settled` |
| `awaited_east_m` | `expected_east_m` |
| `held` (a knob being dragged) | `dragging` |
| `turned` (edited settings) | `edited` |
| `latest` | `recent` |
| `let capsule = capsule(crouched)` | `let terrain_capsule = capsule_for(crouched)` |
| `let said = said(..)` | `let text = value_text(..)` |
| parameter `local` beside module `local` | `in_this_frame` |
| `told_as`, "a new telling" (a slot's reuse count) | `generation` |
| `let (least, most) = knob.range()` | `let (min, max) = knob.range()` |
| `eyes_below_the_head`, `middle_of_the_head` | `eye_below_head_centre`, `head_centre` |
| `jumps_in_the_air`, `jumped_in_the_air` (a limit and a count) | `max_air_jumps`, `air_jumps_taken` |
| `from_the_body`, `into_the_body_as_it_was` (rotations) | `body_to_placement`, `placement_to_prior_body` (a rotation is `from_to_to`) |
| `let most = max_change_per_tick(..)` | `let max_change = ..` |
| `lit_share` | `lit_fraction` |
| `over_the_floor_m`, `under_the_ground_m`, `to_the_horizon_m` | `height_over_floor_m`, `depth_under_ground_m`, `horizon_distance_m` (the quantity, not a preposition) |
| `facing_the_sun`, `off_the_middle` (a cosine, a squared radius) | `sun_cos`, `radius_squared` (say what the number is) |
| `least`, `most` (bounds of a range) | `min_top_distance`, `max_top_distance` |
| `once_the_own_body_is_here` (a tuple of systems) | `own_body_systems` |
| `pulled: MidTickFooting` | `mid_tick` |
| shader `ndc_a_pixel`, varying `on_a_pixel` (a luminance) | `ndc_per_px`, `pixel_luminance` |
| closures `ground_with_a_ridge_behind`, `under_a_roof` | `ridged_ground`, `roofed_ground` |
| `is_given_a_child_flag` | `has_child_flag` |
| fields `leaning: LeanTravel`, `settling: PostureBlend`, `standing: IdleClock` | `lean`, `posture`, `idle_clock` (a renamed type's fields and docs follow its noun) |
| `stands: FootPlacement`, `ran: ShapeProgress`, `played: Option<ShapeSpan>` | `foot_placement`, `shape_progress`, `span` (`placement` alone already means the body's origin, and `progress` a `units::Progress`) |
| test locals `a_ticks_rise_m`, `not_a_number`, `the_other_way`, `up_a_step` | `tick_rise_m`, `nan_move`, `other_way`, `raised_feet` (no articles in locals) |
| `let into_a_jog = jog_fraction(..)` | `jog_blend`, never `let jog_fraction = jog_fraction(..)` |
| `MotionInput.input: &WalkInput`, read as `input.input.along` | `walk_input` (a field never repeats the parameter it is read through) |
| `HeldSlot.index` beside `release(slot: u32)`, `Pen.held_slot`, `UNUSED_SLOT`, shader `let slot` | `index`, `held_index`, `UNUSED_HELD_INDEX`: the number is an index, the slot is the place it picks |
| test closure `outcome` beside a function `outcome` | `outcome_for_frames_saved` (a local never shadows the function it calls) |

## Constants

| Was | Is |
|---|---|
| `HEAD_TURNS_FREELY` | `HEAD_FREE_TURN_RAD` |
| `head::HEAD_FREE_TURN_RAD`, `film::FILM_FRAMES_PER_S` (written through the module) | `head::FREE_TURN_RAD`, `film::FRAMES_PER_S`; one imported and used bare elsewhere, like `CLOCK_SYNC_EVERY_S`, keeps its prefix |
| `SNAP_PAST_M`, `EASE_AT_MOST_M` (one idea, two names) | `SNAP_DISTANCE_M` in each module |
| `CORRECTION_EASED_S` | `CORRECTION_SLIDE_S` |
| `BOOM_SAMPLE_M` | `BOOM_SAMPLE_SPACING_M` |
| `ROWS_APART_PX`, `ROW_TALL_PX`, `TICK_WIDE_PX` | `ROW_GAP_PX`, `ROW_HEIGHT_PX`, `TICK_WIDTH_PX` |
| `RULE_PX` ("rule" coined for a slider track) | `SLIDER_WIDTH_PX` |
| `GROUND` (a panel colour, in a game with ground) | `PANEL_BACKGROUND` |
| `NOTE` | `HINT_TEXT` |
| `KEY_OF_EACH` | `KEY_BINDINGS` |
| `NEAR_M`, `MID_M` | `NEAR_RING_M`, `MID_RING_M` |
| `TICKS_A_SECOND` beside `TICKS_PER_S` | one name |
| `120` with "two seconds" in its doc | `2 * TICKS_PER_S` |
| `INPUTS_KEPT_AT_MOST`, `CROUCH_LOWERS_THE_EYE_BY_OVER_M` | `MAX_WAITING_INPUTS`, `MIN_CROUCH_EYE_DROP_M` (at most, at least: `MAX_`, `MIN_`) |
| `MIN_SHARE_ALONG_THE_GROUND` | `MIN_GROUND_FRACTION` |
| `GRAVITY_METRES_PER_SECOND_SQUARED`, `HIGHEST_RISE_METRES` | `GRAVITY_M_S2`, `MAX_RISE_M` (unit suffixes, never spelled out) |
| `A_FIGHTING_STANCE_IS_WIDER_TIMES`, `STILL_ON_ITS_WAY` (a sentence) | `FIGHTING_STANCE_WIDTH_FACTOR`, `UNSTEERED_COS_TOLERANCE` |
| `MOON_DIMMING_PER_DEGREE_TO_THE_FOURTH`, `MAP_IS_SRGB` | `MOON_DIMMING_PER_DEG4`, `MAP_SRGB` |
| `EARTHSHINE_SHARE`, `MOON_DISC_SHARE_OF_FAR_PLANE` | `EARTHSHINE_FRACTION`, `MOON_DISC_FAR_PLANE_FRACTION` |
| `A_MILLIMETRE_M`, `A_STEP_M`, `A_TENTH_OF_AN_HOUR` | `MILLIMETRE_M`, `STEP_M`, `HOURS_TOLERANCE` (no article) |
| `PLACES_ACROSS_A_PIXEL`, `FRAMES_WITHOUT_A_CLOCK` | `PLACES_PER_PIXEL`, `FRAMES_WITHOUT_CLOCK` |
| `PLACES_PER_PIXEL` (16 across each way, 256 a pixel) | `PLACES_ACROSS_PIXEL` (say the quantity it is) |
| `LANDING_S` (a wait longer than any jump, not a landing's length) | `LAND_WAIT_S` |
| `HOURS_TOLERANCE`, `REAL_S_BEFORE_RESYNC` | `TOLERANCE_HOURS`, `REAL_TIME_BEFORE_RESYNC_S` (the unit goes last) |
| `LOW_ALTITUDE_M` beside `HIGH_UP` | `LOW_ALTITUDE_M`, `HIGH_ALTITUDE_M` (a pair reads as a pair, both with units) |
| `BEING_WRITTEN_SUFFIX` | `TEMPORARY_SUFFIX` |

## Saved keys

A key written to a file is a name too, and changes with the field it holds (Mason, 2026-12-05).
Saves under the old key are orphaned, not migrated.

| Was | Is |
|---|---|
| `game_time_s` written as `"game_seconds"` by `#[serde(rename)]` | `"game_time_s"`, the field's own name |
| knobs `touchdown_share`, `reach_share` (saved "touchdown share", "leg reach") | `touchdown_fraction`, `reach_fraction` ("touchdown fraction", "reach fraction") |
| `landing_absorb_most` ("landing absorb most") | `max_landing_dip` ("max landing dip") |
| `hips_into_the_way` ("hips into the way"), an angle | `diagonal_hip_turn` ("diagonal hip turn") |

## Test names

Name the behaviour, not today's numbers.
`a_client_is_sent_a_body_150_m_from_its_own_and_not_one_250_m_away` became
`a_client_is_sent_a_body_inside_the_view_range_and_not_one_outside_it`.

A test name is a sentence, and a replace-all of a helper's name runs through any sentence that
contains it. Renaming the helper `coming_in_at` to `inward_fade` turned
`a_tile_going_out_and_one_coming_in_at_the_same_pace_show_every_pixel_once` into
`a_tile_going_out_and_one_inward_fade_the_same_pace_show_every_pixel_once`. After every
replace-all, search for the new name inside `fn` lines and longer identifiers and repair any
sentence it damaged.

## How to tell a bad name before a reviewer does

- It ends in `-ed` or `-ing` and is a type or a `&mut self` method.
- It is a clause: it has `the`, `its`, `is`, `of_a`, `with_the` in the middle of it.
- It says `most`, `least` or `share` where `max`, `min` or `fraction` is the word.
- It needs its doc comment to say what kind of thing it is.
- A second name for the same idea exists somewhere in the repo.
- The UI label, the flag and the field use three different words.
