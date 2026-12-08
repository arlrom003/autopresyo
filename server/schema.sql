CREATE TABLE IF NOT EXISTS dataset_versions (
  version text PRIMARY KEY,
  observed_on date NOT NULL,
  source_sha256 char(64) NOT NULL,
  imported_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_roles (
  user_id uuid NOT NULL,
  role text NOT NULL CHECK (role IN ('analyst', 'admin')),
  PRIMARY KEY (user_id, role)
);

CREATE TABLE IF NOT EXISTS marketplace_profiles (
  user_id uuid PRIMARY KEY,
  role text NOT NULL CHECK (role IN ('buyer', 'seller')),
  display_name text NOT NULL CHECK (length(display_name) BETWEEN 2 AND 80),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS marketplace_listings (
  id uuid PRIMARY KEY,
  seller_id uuid NOT NULL REFERENCES marketplace_profiles(user_id),
  make text NOT NULL,
  model text NOT NULL,
  year integer NOT NULL CHECK (year BETWEEN 1900 AND 2100),
  mileage_km integer CHECK (mileage_km BETWEEN 0 AND 1000000),
  transmission text CHECK (transmission IN ('automatic', 'manual', 'cvt', 'other')),
  fuel_type text CHECK (fuel_type IN ('gasoline', 'diesel', 'hybrid', 'electric', 'other')),
  asking_price_centavos bigint NOT NULL CHECK (asking_price_centavos > 0),
  location text NOT NULL,
  description text NOT NULL,
  photo_file text,
  photo_files jsonb NOT NULL DEFAULT '[]'::jsonb,
  tag_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'withdrawn')),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS photo_file text;
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS tag_ids jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS mileage_km integer CHECK (mileage_km BETWEEN 0 AND 1000000);
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS transmission text CHECK (transmission IN ('automatic', 'manual', 'cvt', 'other'));
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS fuel_type text CHECK (fuel_type IN ('gasoline', 'diesel', 'hybrid', 'electric', 'other'));
ALTER TABLE marketplace_listings ADD COLUMN IF NOT EXISTS photo_files jsonb NOT NULL DEFAULT '[]'::jsonb;
CREATE INDEX IF NOT EXISTS marketplace_listings_recent ON marketplace_listings (created_at DESC) WHERE status = 'active';

CREATE TABLE IF NOT EXISTS marketplace_photo_blobs (
  filename text PRIMARY KEY,
  content bytea NOT NULL
);

CREATE TABLE IF NOT EXISTS marketplace_conversations (
  id uuid PRIMARY KEY,
  listing_id uuid NOT NULL REFERENCES marketplace_listings(id),
  buyer_id uuid NOT NULL REFERENCES marketplace_profiles(user_id),
  seller_id uuid NOT NULL REFERENCES marketplace_profiles(user_id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (listing_id, buyer_id),
  CHECK (buyer_id <> seller_id)
);
CREATE INDEX IF NOT EXISTS marketplace_conversations_seller ON marketplace_conversations (seller_id, created_at DESC);

CREATE TABLE IF NOT EXISTS marketplace_messages (
  id uuid PRIMARY KEY,
  conversation_id uuid NOT NULL REFERENCES marketplace_conversations(id),
  sender_id uuid NOT NULL REFERENCES marketplace_profiles(user_id),
  body text NOT NULL CHECK (length(body) BETWEEN 1 AND 2000),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS marketplace_messages_thread ON marketplace_messages (conversation_id, created_at, id);

CREATE TABLE IF NOT EXISTS vehicle_listings (
  id text PRIMARY KEY,
  dataset_version text NOT NULL REFERENCES dataset_versions(version),
  make text NOT NULL,
  model text NOT NULL,
  year integer NOT NULL CHECK (year BETWEEN 1900 AND 2100),
  asking_price_centavos bigint NOT NULL CHECK (asking_price_centavos > 0),
  mileage_km integer CHECK (mileage_km >= 0),
  mileage_stated text,
  transmission text,
  fuel text,
  location_stated text,
  source_group text NOT NULL,
  source_post_url text,
  commerce_url text,
  observed_on date NOT NULL,
  claims jsonb NOT NULL DEFAULT '[]',
  issues jsonb NOT NULL DEFAULT '[]',
  tag_ids jsonb NOT NULL DEFAULT '[]',
  quality_flags jsonb NOT NULL DEFAULT '[]',
  price_evidence text,
  local_photo_path text
);

CREATE INDEX IF NOT EXISTS vehicle_listings_make_model_year ON vehicle_listings (make, model, year);
CREATE INDEX IF NOT EXISTS vehicle_listings_price ON vehicle_listings (asking_price_centavos);
CREATE INDEX IF NOT EXISTS vehicle_listings_observed ON vehicle_listings (observed_on);

-- Supabase exposes public-schema tables through PostgREST; only FastAPI should read them.
ALTER TABLE dataset_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketplace_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketplace_listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketplace_photo_blobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketplace_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketplace_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE vehicle_listings ENABLE ROW LEVEL SECURITY;
