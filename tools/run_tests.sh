#!/usr/bin/env bash
# Runs every test: the addon in a mock WoW (Lua via lupa), the program under mono (test build with -define:TESTS)
# against a mock Google, Code.gs in Node, and the UI walk-throughs in Xvfb. Scratch files: $MSS_TEST_TMP.
#   tools/run_tests.sh            everything
#   tools/run_tests.sh --no-ui    without the Xvfb tests
set -uo pipefail
cd "$(dirname "$0")/.."
export MSS_TEST_TMP=${MSS_TEST_TMP:-${TMPDIR:-/tmp}/mss-tests}
mkdir -p "$MSS_TEST_TMP"
EXE=$MSS_TEST_TMP/mss.exe
bash tools/build_test_exe.sh "$EXE" || exit 1
bash tools/cs_host/build.sh || exit 1
python3 tools/i18n/build.py --check || exit 1
python3 tools/i18n/build_sheet.py --check || exit 1
python3 tools/catalog/routes.py || exit 1             # (place names: rares/place_names.json from place_names.py)             # Routes.lua matches tools/catalog/rares/routes.json
python3 tools/catalog/addon_catalog.py || exit 1
python3 tools/catalog/tips.py || exit 1               # Tips.lua matches the catalog's farming tips
python3 tools/catalog/statistic_ids.py || exit 1   # catalog «ID статистики» and Statistics.lua match the list
cd tools/tests
F=fixtures
failed=0
run() {
  local out
  out=$(timeout 900 python3 "$@" 2>&1)
  local code=$?
  echo "$1: $(echo "$out" | tail -1)"
  if [ $code -ne 0 ]; then
    echo "$out" | grep -E '^(FAIL|Traceback|  File|[A-Za-z]+Error)' | head -20
    failed=1
  fi
}
run test_addon2.py
run test_addon_standalone.py
run test_addon_parity.py
run test_addon_left.py
run test_addon_drops.py
run test_addon_drops_review.py
run test_addon_chance.py
run test_addon_journal.py
run test_addon_audit.py
run test_addon_modules.py
run test_addon_firstrun.py
run test_addon_cache.py
run test_addon_countnow.py
run test_addon_matching.py
run test_addon_iteration2.py
run test_addon_plan_menu.py
run test_addon_speed.py
run test_addon_refresh.py
run test_addon_notfarmed.py
run test_addon_farmlike.py
run test_addon_roster.py
run test_addon_marks.py
run test_addon_perfmode.py
run test_addon_farm.py
run test_addon_npc.py
run test_addon_map.py
run test_addon_coin.py
run test_addon_login.py
run test_addon_rarity.py
run test_addon_extras.py
run test_addon_runs.py
run test_addon_history.py
run test_addon_planner.py
run test_addon_plan_marks.py
run test_addon_clock.py
run test_addon_door.py
run test_addon_track.py
run test_addon_shadowlands.py
run test_addon_plan_review.py
run test_addon_ahead.py
run test_addon_repeat.py
run test_addon_undo.py
run test_addon_walk.py
run test_addon_rules.py
run test_addon_friendly.py
run test_addon_fronts.py
run test_addon_upcoming.py
run test_addon_foreign.py
run test_addon_lockouts.py
run test_addon_play.py
run test_addon_everyday.py
run test_addon_look.py
run test_addon_basics.py
run test_addon_levels.py
run test_addon_hidden.py
run test_addon_moves.py
run test_addon_search.py
run test_addon_group.py
run test_addon_guild.py
run test_addon_tour.py
run test_addon_check.py
run test_layout7.py
run test_layout8.py
run test_layout9.py
run test_layout10.py
run test_layout11.py
run test_layout12.py
run test_layout13.py
run test_arrivals.py
run test_own_data.py
run test_program_each_file.py
run test_realms.py
run test_encounters.py
run test_routes_from_probe.py
run test_minimap.py
run test_offline.py
run test_attempts_addon.py
run test_collection.py
run test_locale.py
run test_addon_api.py
run test_addon_finder.py
run test_addon_selftest.py
run test_addon_monkey.py
run test_addon_guild_pair.py
run test_addon_review.py
run test_addon_rest_review.py
run test_addon_each_file.py
run test_addon_each_file2.py
run test_addon_each_file3.py
run test_addon_each_file4.py
run test_addon_each_file5.py
run test_addon_each_file6.py
run test_addon_each_file7.py
run test_addon_been.py
run test_addon_killed_line.py
run test_addon_closed.py
run test_addon_bought.py
run test_addon_solo_weeks.py
run test_addon_group_review.py
run test_addon_patch.py
run test_entrances.py
run test_gamedata.py
run test_collection_sync.py
run test_layout22.py
run test_attempts.py
run test_local_book.py
run test_stats_receiver.py
run test_bump.py
run test_release_plan.py
run e2e_google.py "$EXE"
run e2e_week.py "$EXE"
run e2e_lost_answers.py "$EXE" "$F/MountSheetSync-2.1-test.exe"
run e2e_collection.py "$EXE" "$F/MountSheetSync-2.0-test.exe"
run e2e_chars.py "$EXE" "$F/MountSheetSync-2.1-test.exe"
run e2e_script.py "$EXE"
run e2e_lang.py "$EXE"
run e2e_local.py "$EXE"
run e2e_data_folder.py "$EXE"
run e2e_update.py "$EXE"
if [ "${1:-}" != "--no-ui" ]; then
  run ui_google.py "$EXE"
run ui_local.py "$EXE"
  run ui_lang.py "$EXE"
  run ui_update.py "$EXE"
  run e2e_install.py "$EXE"
fi
exit $failed
