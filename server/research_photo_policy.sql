-- Run after uploading the reviewed photos to the private research-photos bucket.
-- Signed-in users can request one-hour photo URLs; uploads and changes remain restricted.
CREATE POLICY research_photos_authenticated_read
ON storage.objects FOR SELECT TO authenticated
USING (bucket_id = 'research-photos');
