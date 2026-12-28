import os

import pytest

from ocs.agents.influxdb_publisher.drivers import _get_credentials
from ocs.common.influxdb_drivers import format_data, timestamp2influxtime


@pytest.mark.parametrize("t,protocol,expected",
                         [(1615389657.2904894, 'json', '2021-03-10T15:20:57.290489'),
                          (1615389657.2904894, 'line', 1615389657290489344)])
def test_timestamp2influxtime(t, protocol, expected):
    """Test converting timestamps to InfluxDB compatible formats."""
    assert timestamp2influxtime(t, protocol) == expected


def test_format_data_line():
    """Test passing int, float, string to InfluxDB line protocol."""

    # Not a real feed, but this is all we need for influxdb_drivers.format_data
    feed = {'agent_address': 'test_address',
            'feed_name': 'test_feed'}
    data = {'test': {'block_name': 'test',
                     'timestamps': [1615394417.3590388],
                     'data': {'key1': [1],
                              'key2': [2.3],
                              'key3': ["test"]},
                     }
            }

    expected = 'test_address,feed=test_feed key1=1i,key2=2.3,key3="test" 1615394417359038720'
    assert format_data(data, feed, 'line')[0] == expected

    # Now test single timestamp structure
    feed = {'agent_address': 'test_address',
            'feed_name': 'test_feed'}
    data = {'test': {'block_name': 'test',
                     'timestamp': 1615394417.3590388,
                     'data': {'key1': 1,
                              'key2': 2.3,
                              'key3': "test"},
                     }
            }

    expected = 'test_address,feed=test_feed key1=1i,key2=2.3,key3="test" 1615394417359038720'
    assert format_data(data, feed, 'line')[0] == expected


def test_format_data_json():
    """Test passing int, float, string to InfluxDB json protocol."""

    # Not a real feed, but this is all we need for influxdb_drivers.format_data
    feed = {'agent_address': 'test_address',
            'feed_name': 'test_feed'}
    data = {'test': {'block_name': 'test',
                     'timestamps': [1615394417.3590388],
                     'data': {'key1': [1],
                              'key2': [2.3],
                              'key3': ["test"]},
                     }
            }

    expected = {'fields': {'key1': 1, 'key2': 2.3, 'key3': 'test'},
                'measurement': 'test_address',
                'tags': {'feed': 'test_feed'},
                'time': '2021-03-10T16:40:17.359039'}
    assert format_data(data, feed, 'json')[0] == expected

    # Now test single timestamp structure
    feed = {'agent_address': 'test_address',
            'feed_name': 'test_feed'}
    data = {'test': {'block_name': 'test',
                     'timestamp': 1615394417.3590388,
                     'data': {'key1': 1,
                              'key2': 2.3,
                              'key3': "test"},
                     }
            }

    expected = {'fields': {'key1': 1, 'key2': 2.3, 'key3': 'test'},
                'measurement': 'test_address',
                'tags': {'feed': 'test_feed'},
                'time': '2021-03-10T16:40:17.359039'}
    assert format_data(data, feed, 'json')[0] == expected


def test_format_data_w_tags():
    """Test passing int, float, string to InfluxDB line protocol, with new tags."""

    # Not a real feed, but this is all we need for influxdb_drivers.format_data
    feed = {'agent_address': 'test_address.test_instance',
            'feed_name': 'test_feed',
            'agent_class': 'TestAgent'}
    data = {'test': {'block_name': 'test',
                     'timestamps': [1615394417.3590388],
                     'influxdb_tags': {'key1': {'key': 1, '_field': 'value'},
                                       'key2': {'key': 2, '_field': 'value'},
                                       'key3': {'key': 3, '_field': 'value'}},
                     'data': {'key1': [1],
                              'key2': [2.3],
                              'key3': ["test"]},
                     }
            }

    # test 'line' protocol
    expected = ['TestAgent,feed=test_feed,address_root=test_address,instance_id=test_instance,key=1 value=1i 1615394417359038720',
                'TestAgent,feed=test_feed,address_root=test_address,instance_id=test_instance,key=2 value=2.3 1615394417359038720',
                'TestAgent,feed=test_feed,address_root=test_address,instance_id=test_instance,key=3 value="test" 1615394417359038720']
    assert format_data(data, feed, 'line') == expected

    # test 'json' protocol
    expected = [{'fields': {'value': 1},
                 'measurement': 'TestAgent',
                 'tags': {'feed': 'test_feed',
                          'instance_id': 'test_instance',
                          'address_root': 'test_address',
                          'key': 1},
                 'time': '2021-03-10T16:40:17.359039'},
                {'fields': {'value': 2.3},
                 'measurement': 'TestAgent',
                 'tags': {'feed': 'test_feed',
                          'instance_id': 'test_instance',
                          'address_root': 'test_address',
                          'key': 2},
                 'time': '2021-03-10T16:40:17.359039'},
                {'fields': {'value': 'test'},
                 'measurement': 'TestAgent',
                 'tags': {'feed': 'test_feed',
                          'instance_id': 'test_instance',
                          'address_root': 'test_address',
                          'key': 3},
                 'time': '2021-03-10T16:40:17.359039'}]
    assert format_data(data, feed, 'json') == expected


@pytest.mark.parametrize("protocol", ["line", "json"])
@pytest.mark.parametrize("tagged", [False, True])
def test_format_data_inf_time(protocol, tagged, capsys):
    """Test passing unrealistically large time."""

    # Not a real feed, but this is all we need for Publisher.format_data
    feed = {'agent_address': 'observatory.thermometer-1',
            'agent_class': 'Thermometer',
            'feed_name': 'temperatures'}
    data = {'test': {'block_name': 'test',
                     'timestamps': [1e1000],  # big enough time to cause OverflowError
                     'data': {'key1': [1]},
                     }
            }
    if tagged:
        data['test']['influxdb_tags'] = {'key1': {'_field': 'value'}}

    assert format_data(data, feed, protocol) == []
    warning = capsys.readouterr().out
    assert feed['agent_address'] in warning
    assert feed['feed_name'] in warning
    assert "Dropping this data point." in warning


def test__get_credentials(tmp_path):
    # Defaults
    assert _get_credentials() == ('root', 'root')

    # Set from file
    d = tmp_path
    username_file = d / "username"
    username_file.write_text("admin", encoding="utf-8")
    password_file = d / "password"
    password_file.write_text("testpass", encoding="utf-8")

    os.environ['INFLUXDB_USERNAME_FILE'] = str(username_file)
    os.environ['INFLUXDB_PASSWORD_FILE'] = str(password_file)
    assert _get_credentials() == ('admin', 'testpass')

    # Set from env var
    os.environ['INFLUXDB_USERNAME'] = 'user_var'
    os.environ['INFLUXDB_PASSWORD'] = 'pass_var'
    assert _get_credentials() == ('user_var', 'pass_var')

    # Cleanup
    vars_ = ['INFLUXDB_USERNAME_FILE',
             'INFLUXDB_PASSWORD_FILE',
             'INFLUXDB_USERNAME',
             'INFLUXDB_PASSWORD']
    for v in vars_:
        os.environ.pop(v)
