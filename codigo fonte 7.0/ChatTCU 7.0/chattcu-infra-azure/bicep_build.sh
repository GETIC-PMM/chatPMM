#!/bin/bash
mkdir trivy
ls -1 modules > bicep_files
while read LINE; do
    if ! [ -z "$LINE" ]; then
       az bicep build --file modules/$LINE --outdir trivy
    fi
done < bicep_files

rm -f bicep_files

az bicep build-params --file apim-e-openai/apim-e-openai-dev.bicepparam --outfile trivy/trivy-apim-e-openai-dev.json
az bicep build-params --file apim-e-openai/apim-e-openai-prod.bicepparam --outfile trivy/trivy-apim-e-openai-prod.json
az bicep build-params --file quota-api-for-apim/quota-dev.bicepparam --outfile trivy/trivy-quota-dev.json
az bicep build-params --file quota-api-for-apim/quota-prod.bicepparam --outfile trivy/trivy-quota-prod.json