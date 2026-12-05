"""Targeted tests for new helpers; provider sandbox tests remain mandatory."""
import asyncio
import json
from urllib.parse import parse_qs

import httpx

from app.services.publish_safety import aggregate_status, brands_match, stable_key
from app.services.native_publish import publish_facebook, publish_youtube


def test_aggregate_and_brand():
    assert aggregate_status(["PUBLISHED", "SCHEDULED"]) == "SCHEDULED"
    assert aggregate_status(["PUBLISHED", "FAILED"]) == "PARTIALLY_PUBLISHED"
    assert aggregate_status(["PUBLISHED", "UNCERTAIN"]) == "UNCERTAIN"
    assert aggregate_status(["PUBLISHED", "PUBLISHED"]) == "PUBLISHED"
    assert not brands_match(None, "brand-a")
    assert not brands_match("brand-a", "brand-b")
    assert brands_match("brand-a", "brand-a")
    assert stable_key("c", 1, "a") == stable_key("c", 1, "a")
    assert stable_key("c", 1, "a") != stable_key("c", 2, "a")


def test_facebook_all_photos():
    async def run():
        calls = []
        def handler(req):
            calls.append(req)
            body = parse_qs(req.content.decode())
            if req.url.path.endswith('/photos'):
                assert body['published'] == ['false']
                return httpx.Response(200, json={'id': str(len(calls))})
            assert req.url.path.endswith('/feed')
            assert json.loads(body['attached_media[0]'][0]) == {'media_fbid': '1'}
            assert json.loads(body['attached_media[1]'][0]) == {'media_fbid': '2'}
            return httpx.Response(200, json={'id': 'page_post'})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            out = await publish_facebook(client,'v23.0','page','test','carousel',['https://media.example/a.jpg','https://media.example/b.jpg'],'caption')
        assert out['remote_media_id'] == 'page_post'
        assert len(calls) == 3
    asyncio.run(run())


def test_youtube_transfers_video_bytes():
    async def run():
        video = b'fake-video-bytes'
        def handler(req):
            if req.url.host == 'media.example':
                return httpx.Response(200, content=video, headers={'content-type':'video/mp4'})
            if req.method == 'POST':
                assert req.url.params['uploadType'] == 'resumable'
                assert 'source_media_url' not in json.loads(req.content)
                return httpx.Response(200,headers={'Location':'https://www.googleapis.com/upload/session'})
            if req.method == 'PUT':
                assert req.content == video
                assert req.headers['content-range'] == f'bytes 0-{len(video)-1}/{len(video)}'
                return httpx.Response(201,json={'id':'vid'})
            return httpx.Response(200,json={'items':[{'status':{'privacyStatus':'public'},'processingDetails':{'processingStatus':'succeeded'}}]})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            out=await publish_youtube(client,'test',['https://media.example/video.mp4'],'Title')
        assert out['remote_media_id']=='vid'
    asyncio.run(run())


def test_linkedin_native_image_urn():
    from app.services.native_publish import publish_linkedin

    async def run():
        def handler(req):
            if req.url.host == 'media.example':
                return httpx.Response(200, content=b'fake-jpeg', headers={'content-type':'image/jpeg'})
            if req.url.path == '/rest/images':
                assert json.loads(req.content)['initializeUploadRequest']['owner'] == 'urn:li:person:test'
                return httpx.Response(200, json={'value':{'uploadUrl':'https://www.linkedin.com/dms-uploads/test','image':'urn:li:image:test'}})
            if req.method == 'PUT':
                assert req.content == b'fake-jpeg'
                return httpx.Response(201)
            if req.method == 'GET':
                return httpx.Response(200, json={'status':'AVAILABLE'})
            assert req.url.path == '/rest/posts'
            assert json.loads(req.content)['content']['media']['id'] == 'urn:li:image:test'
            return httpx.Response(201, headers={'x-restli-id':'urn:li:share:test'})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            out = await publish_linkedin(client,'urn:li:person:test','test','image',['https://media.example/a.jpg'],'Caption')
        assert out['remote_media_id'] == 'urn:li:share:test'
    asyncio.run(run())


def test_final_timeout_is_uncertain():
    from app.services.native_publish import NativePublishError

    async def run():
        def handler(req):
            raise httpx.ReadTimeout('unknown result', request=req)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            try:
                await publish_facebook(client,'v23.0','page','test','text',[],'caption')
            except NativePublishError as exc:
                assert exc.uncertain
            else:
                raise AssertionError('Expected uncertain result')
    asyncio.run(run())
