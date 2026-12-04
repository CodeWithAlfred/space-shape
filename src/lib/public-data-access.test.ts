import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

const migrationSql = readFileSync(
  new URL("../../drizzle/migrations/0000_limit_public_profile_and_interaction_data.sql", import.meta.url),
  "utf8",
);
const threadedCommentsSql = readFileSync(
  new URL("../../drizzle/migrations/0003_threaded_listing_comments.sql", import.meta.url),
  "utf8",
);
const commentMutationSql = readFileSync(
  new URL("../../drizzle/migrations/0004_limit_comment_mutations_to_authors.sql", import.meta.url),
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

describe("threaded listing comments", () => {
  it("stores each reply under a parent comment and preserves replies when a parent is deleted", () => {
    assert.match(threadedCommentsSql, /ADD COLUMN parent_id uuid;/);
    assert.match(
      threadedCommentsSql,
      /FOREIGN KEY \(parent_id\) REFERENCES public\.listing_comments\(id\) ON DELETE SET NULL/,
    );
  });

  it("rejects replies to another listing and prevents circular threads", () => {
    const validator = threadedCommentsSql.match(
      /CREATE OR REPLACE FUNCTION public\.validate_listing_comment_parent\(\)[\s\S]*?\$\$;/,
    )?.[0];

    assert.ok(validator, "comment parent validation trigger exists");
    assert.match(validator, /parent_listing_id IS DISTINCT FROM NEW\.listing_id/);
    assert.match(validator, /WITH RECURSIVE ancestors/);
    assert.match(validator, /WHERE comment_id = NEW\.id/);
  });

  it("keeps replies publicly readable through the curated view", () => {
    const viewSql = threadedCommentsSql.match(
      /CREATE OR REPLACE VIEW public\.public_listing_comments[\s\S]*?FROM public\.listing_comments;/,
    )?.[0];

    assert.ok(viewSql, "public listing comments view exists");
    assert.match(viewSql, /SELECT id, listing_id, author_id, body, created_at, parent_id/);
    assert.doesNotMatch(viewSql, /updated_at/);
  });
});

describe("comment ownership controls", () => {
  it("allows only signed-in authors to edit their own comments", () => {
    assert.match(
      commentMutationSql,
      /CREATE POLICY "Authors update their comments"[\s\S]*?FOR UPDATE[\s\S]*?TO authenticated[\s\S]*?USING \(auth\.uid\(\) = author_id\)[\s\S]*?WITH CHECK \(auth\.uid\(\) = author_id\)/,
    );
  });

  it("allows only signed-in authors to delete their own comments", () => {
    assert.match(
      commentMutationSql,
      /CREATE POLICY "Authors delete their comments"[\s\S]*?FOR DELETE[\s\S]*?TO authenticated[\s\S]*?USING \(auth\.uid\(\) = author_id\)/,
    );
  });
});