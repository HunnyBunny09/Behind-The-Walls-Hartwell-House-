-- A Game ID can never change once it has been assigned at registration.
-- (Registration inserts a temporary PENDING-... value and replaces it with
-- SOUL-NNNNN in the same transaction; after that the value is frozen.)
CREATE TRIGGER players_game_id_immutable
BEFORE UPDATE OF game_id ON players
WHEN OLD.game_id NOT LIKE 'PENDING-%' AND NEW.game_id IS NOT OLD.game_id
BEGIN
    SELECT RAISE(ABORT, 'game_id cannot be changed');
END;
