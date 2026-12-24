# Astra · ограниченный эксперимент непрерывной локальной очереди


## 25.12.2026 · физический ORT queue smoke/reopen

**Физический smoke/reopen подтверждён 25.12.2026 00:20 МСК:** ORT Queue Lab 0.1, model=1, ABI/page=1, 8/25 000, checkpoint 2, background 0, mode 1, code 12, последний batch 4, wall 485 ms, encode 248 ms, max thermal status 0. Владелец выполнил 1→2→3, закрыл, открыл и ещё раз 3. Это реальный локальный JNI/ORT + SQLite с сохранением прогресса при обычном закрытии; не force-stop/process death/reboot, не 16 минут, не end-to-end 25k. Не повторять этот smoke. [Протокол](PHYSICAL_SMOKE.md).

**Готово**: сборка изолированного APK, Linux host inference и физический Android smoke/reopen (8/25k, 2 checkpoint, code12), подтверждено владельцем. **Не готово к production**: физические 16 мин Android, thermal/energy/charging-job/reboot и 16 KiB support. Не подключать этот стенд к IndexedDB Likerx, не извлекать TikTok и не терять manual overrides.

**Smoke/обычный reopen уже пройден**, [фактический протокол](PHYSICAL_SMOKE.md). Не просить владельца повторить. Дальнейшие тесты только при новой гипотезе: force-stop/reboot, 16 мин matched idle/work и charging job в отдельной приёмке.

**Зависимости:** неизменённые p2-android-tokenizer LocalTokenizer.java/LocalEncoder.java (DJL .33 / ORT 1.23.2), общие SQL statements p2-durable-embedding-queue; их SHA проверяются build.sh. В APK есть tokenizer, нет graph/Internet. Full report содержит размеры и SHA.

**Контракт будущей адаптации (не интегрирован)**: `dirty slot + live rev + full fingerprint + consent epoch → batch 4 → UTF-8 <=4 KiB/valid Unicode → local tokenizer → ORT → check 384 finite f32/L2 → recheck identity/thermal/power/cancel → insert/prune/ack/checkpoint in one SQLite transaction`. Только разрешённые, актуальные локальные свидетельства, URL-only → NEEDS_EVIDENCE. Не пересылать текст в фоновые intent data. Caller должен повторно подтвердить live permission/revision в источнике истины и удалять производные при отзыве; текущий синтетический probe намеренно не реализует main integration.

**Приёмка после smoke**: отдельный matched unplugged idle/work около 16 мин, сравнимые условия, work `encode_ms>0`, монотонный rows/checkpoints, idle `rows_done=0`; отчёт именно о фактическом времени без подмены wall/active. Отключить при перегреве/низком заряде; реальный charging job и reboot проверять отдельно. Незавершённый batch разрешено вычислить повторно; дублирующий эффект запрещён. Смена app/модели/доступа/версия invalidate stale batches. В Linux: 3 аварийных остановки, конечные 8 уникальных/2 checkpoint без dirty. Температура батареи не SoC, charge counters не атрибуция приложению, на части телефонов недоступны. При не-4 KiB gate — не запускать никакой JNI; отдельный совместимый артефакт/тест.
