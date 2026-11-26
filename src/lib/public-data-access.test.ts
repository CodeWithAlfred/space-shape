import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

const migrationSql = readFileSync(
  new URL("../../drizzle/migrations/0000_limit_public_profile_and_interaction_data.sql", import.meta.url),
  "utf8",
);

describe("public profile data access", () => {
  it("keeps private profile fields out of the public view and limits direct reads to the owner", () => {
    const viewSql = migrationSql.match(
      /CREATE OR REPLACE VIEW public\.public_profiles[\s\S]*?FROM public\.profiles;/,
    )?.[0];

    assert.ok(viewSql, "public profile view exists");
    assert.match(viewSql, /SELECT id, full_name, username, avatar_url, headline, bio, career,/);
    assert.match(viewSql, /agency_name, agency_slug, location, website/);
    assert.doesNotMatch(viewSql, /\b(interests|role|onboarded_at|created_at|updated_at)\b/);
    assert.match(migrationSql, /CREATE POLICY "Users can read their own profile"[\s\S]*?USING \(auth\.uid\(\) = id\)/);
  });
});

describe("public follow data access", () => {
  it("publishes only relationship IDs and limits direct reads to either participant", () => {
    const viewSql = migrationSql.match(
      /CREATE OR REPLACE VIEW public\.public_follows[\s\S]*?FROM public\.follows;/,
    )?.[0];

    assert.ok(viewSql, "public follows view exists");
    assert.match(viewSql, /SELECT follower_id, followee_id/);
    assert.doesNotMatch(viewSql, /\bcreated_at\b/);
    assert.match(migrationSql, /CREATE POLICY "Participants can read follow relationships"[\s\S]*?USING \(auth\.uid\(\) = follower_id OR auth\.uid\(\) = followee_id\)/);
  });
});

describe("public listing comment data access", () => {
  it("publishes comment content without internal update timestamps and limits direct reads to authors", () => {
    const viewSql = migrationSql.match(
      /CREATE OR REPLACE VIEW public\.public_listing_comments[\s\S]*?FROM public\.listing_comments;/,
    )?.[0];

    assert.ok(viewSql, "public listing comments view exists");
    assert.match(viewSql, /SELECT id, listing_id, author_id, body, created_at/);
    assert.doesNotMatch(viewSql, /\bupdated_at\b/);
    assert.match(migrationSql, /CREATE POLICY "Authors can read their own comments"[\s\S]*?USING \(auth\.uid\(\) = author_id\)/);
  });
});