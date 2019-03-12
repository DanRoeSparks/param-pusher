import argparse
import boto3
import collections
import configparser
import os
import sys
from pathlib import Path
from ruamel.yaml import YAML

def getPaths(d, parentKey='', separator='/'):
    items = []
    for k, v in d.items():
        newKey = parentKey + separator + k if parentKey else k
        if isinstance(v, collections.MutableMapping):
            items.extend(getPaths(v, newKey, separator).items())
        else:
            items.append((newKey, v))
    return dict(items)


ap = argparse.ArgumentParser()
ap.add_argument("-c", "--config", help="The config file to use", default="pp.ini")
ap.add_argument("-p", "--profile", help="The profile in config file to use", default="DEFAULT")
ap.add_argument("-s", "--secrets", help="The secrets file", default="secrets.yml")
args = ap.parse_args()

setupError = False

if not os.path.isfile(args.config):
    print("Config file not found at " + args.config)
    setupError = True
if not os.path.isfile(args.secrets):
    print("Secrets file not found at " + args.secrets)
    setupError = True

config = configparser.ConfigParser()
config.read(args.config)

if not args.profile in config:
    print("No profile [" + args.profile + "] in " + args.config)
    setupError = True

if setupError:
    print("ERROR: Setup failed. Exiting.")
    sys.exit(1)


ssm = boto3.client('ssm')

    

secretsPath = Path(args.secrets)
yaml = YAML(typ='safe')
yaml.default_flow_style = False
secretsData = yaml.load(secretsPath)
flatSecrets = {}
for key in secretsData:
    tmpDict = getPaths(key, '', '/')
    flatSecrets = {**flatSecrets, **tmpDict}

for s in flatSecrets:
    p = config[args.profile]['basepath'] + "/" + s
    resultMessage = "Putting secret " + p

    if config[args.profile]['keyId']:
        response = ssm.put_parameter(
            Name=p,
            Description='Managed by param-pusher',
            Value=s,
            Type='SecureString',
            KeyId=config[args.profile]['keyId'],
            Overwrite=True
        )
    else:
        response = ssm.put_parameter(
            Name=p,
            Description='Managed by param-pusher',
            Value=s,
            Type='SecureString',
            Overwrite=True
        )

    
    if response['ResponseMetadata']['HTTPStatusCode'] == 200:
        resultMessage += "... Success"
    else:
        resultMessage += "Error: " + response
    print(resultMessage)








