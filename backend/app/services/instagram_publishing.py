async def publish_photo(
        self,
        *,
        account: InstagramAccount,
        access_token: str,
        image_url: str,
        caption: str,
        alt_text: str | None = None,
        on_container_created: Callable[[str], Awaitable[None]] | None = None,
    ) -> PublishResult:
        if not image_url.startswith("https://") and not (self.config.allow_http_upstream and image_url.startswith("http://")):
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="INVALID_MEDIA_URL",
                error_message="Public HTTPS media URL required for Instagram publishing",
                user_message="Invalid media URL: Instagram requires a publicly accessible HTTPS URL.",
            )
        container_id, err_data, status_code = await self.create_container(
            account.ig_user_id,
            access_token,
            {"image_url": image_url, "caption": caption, "alt_text": alt_text},
        )
        if not container_id:
            code, msg = translate_meta_error(err_data, status_code)
            return PublishResult(
                success=False,
                status="FAILED",
                error_code=code,
                error_message=str(((err_data or {}).get("error") or {}).get("message") or "Container creation failed"),
                user_message=msg,
            )
        if on_container_created:
            await on_container_created(container_id)

        # Photo containers can also still be fetching/processing from Supabase storage; poll before publish.
        poll_err = await self.poll_container_until_ready(container_id, access_token)
        if poll_err is not None:
            return poll_err

        return await self.publish_container_and_verify(account.ig_user_id, access_token, container_id)
