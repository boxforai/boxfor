PORT ?= 3000
SLUG ?=

.PHONY: dev test deploy update status

dev:
	PORT=$(PORT) npm run dev

test:
	npm test

deploy:
	npm run deploy:live $(if $(SLUG),-- --slug $(SLUG),)

update:
	npm run deploy:update

status:
	@node -e 'const fs=require("fs");const d=JSON.parse(fs.readFileSync(".boxfor-claim.json","utf8"));console.log("box_id:",d.box_id,"\nslug:  ",d.slug,"\nurl:   ",d.app_url,"\nTTL:   ",d.expiresAt);'
